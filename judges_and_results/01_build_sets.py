"""Step 1. Define the email pools P, V, T, H and pick the 10 Gemini example emails. Standard library only.

  python judges_and_results/01_build_sets.py

Reads  impersonator/emails.jsonl, impersonator/data_80000/train.jsonl, impersonator/gists.jsonl, impersonator/gen_80000.jsonl
Writes judges_and_results/data/pools.json            ids of every pool + counts + flagged test emails
       judges_and_results/data/h200.jsonl            the 200 held-out Jeff emails (judges' "Jeff" examples)
       judges_and_results/data/gemini_examples.jsonl   the 10 P emails shown to Gemini
       judges_and_results/data/t_gists.jsonl         the 100 test gists (v2), in test order idx 0..99
       judges_and_results/data/h_gist_batches/       2 batches for Claude subagents to write the 100 H gists

Pools (no email, and no near-copy of one, sits in two pools):
  P = the impersonator's 80k training emails (first N pool emails; the nested sets are prefixes)
  V = 40 validation emails (chose checkpoints; not used by any judge here)
  T = 100 test emails (the real side of every test; idx = row order, as in gen_*.jsonl)
  H = unused pool emails sharing no 12-word run with any T, V or P email, nor with each other
"""
import argparse
import random

from fs_common import DATA, V2, SEED, N_JEFF, N_FAKES, read_jsonl, write_jsonl, write_json, need, grams, words

ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int, default=SEED)
ap.add_argument("--gist-batch", type=int, default=50)
a = ap.parse_args()
rnd = random.Random(a.seed)

need(V2 / "emails.jsonl", "run from the project folder that contains impersonator/")
E = read_jsonl(V2 / "emails.jsonl")
train80 = [r["messages"][1]["content"] for r in read_jsonl(V2 / "data_80000" / "train.jsonl")]
T = [e for e in E if e["split"] == "test"]
V = [e for e in E if e["split"] == "valid"]
pool = [e for e in E if e["split"] == "pool"]
P, rest = pool[: len(train80)], pool[len(train80):]
assert [e["body"] for e in P] == train80, "data_80000/train.jsonl is not a prefix of the pool: stop and check"

# test order must match the idx used in the generated fakes
gen80 = read_jsonl(V2 / "gen_80000.jsonl")
for r in gen80:
    assert r["real"] == T[r["idx"]]["body"], f"test idx {r['idx']} does not match gen_80000.jsonl: stop and check"
gist_by_id = {r["id"]: r["gist"] for r in read_jsonl(V2 / "gists.jsonl")}
t_gists = []
for i, e in enumerate(T):
    g = gist_by_id[e["id"]]
    assert gen80[i]["prompt"] == "Write an email that says: " + g, f"test gist {i} differs from the one used for the fakes"
    t_gists.append({"idx": i, "id": e["id"], "gist": g})

G = {e["id"]: grams(e["body"]) for e in E}
tv = set().union(*[G[e["id"]] for e in T + V])
pg = set().union(*[G[e["id"]] for e in P])
tg = set().union(*[G[e["id"]] for e in T])
tainted = [i for i, e in enumerate(T) if G[e["id"]] & pg]          # test emails with a near-copy in P
h_clean, seen = [], set()
for e in rest:
    g = G[e["id"]]
    if g & tv or g & pg or g & seen:
        continue
    h_clean.append(e)
    seen |= g
print(f"P {len(P)}  V {len(V)}  T {len(T)}  unused pool {len(rest)}  -> H candidates after near-copy removal {len(h_clean)}")
print(f"test emails with a near-copy (12-word run) in P: {len(tainted)} -> idx {tainted}")
if len(h_clean) < N_JEFF:
    raise SystemExit(f"only {len(h_clean)} clean H emails; need {N_JEFF}")

rnd.shuffle(h_clean)
h200 = h_clean[:N_JEFF]
h_gist = h200[:N_FAKES]           # gists of these 100 prompt the judge-training fakes

# Gemini examples: 10 P emails of ordinary length with no near-copy in T, V or H200
hg = set().union(*[G[e["id"]] for e in h200])
cand = [e for e in P if not (G[e["id"]] & (tv | hg)) and 20 <= words(e["body"]) <= 150]
gemini_ex = rnd.sample(cand, 10)

write_jsonl(DATA / "h200.jsonl", [{"id": e["id"], "body": e["body"], "gist_source": i < N_FAKES} for i, e in enumerate(h200)])
write_jsonl(DATA / "gemini_examples.jsonl", [{"id": e["id"], "body": e["body"]} for e in gemini_ex])
write_jsonl(DATA / "t_gists.jsonl", t_gists)
bdir = DATA / "h_gist_batches"
bdir.mkdir(parents=True, exist_ok=True)
for k in range(0, len(h_gist), a.gist_batch):
    b = h_gist[k:k + a.gist_batch]
    write_json(bdir / f"batch_{k // a.gist_batch:02d}.json", [{"n": j + 1, "id": e["id"], "body": e["body"]} for j, e in enumerate(b)])
write_json(DATA / "pools.json", dict(
    seed=a.seed,
    counts=dict(P=len(P), V=len(V), T=len(T), unused_pool=len(rest), H_clean=len(h_clean), H_used=len(h200), H_gist=len(h_gist)),
    P_ids=[e["id"] for e in P], V_ids=[e["id"] for e in V], T_ids=[e["id"] for e in T],
    H200_ids=[e["id"] for e in h200], H_gist_ids=[e["id"] for e in h_gist], gemini_example_ids=[e["id"] for e in gemini_ex],
    tainted_test_idx=tainted))
print(f"wrote {DATA}/pools.json, h200.jsonl ({len(h200)}), gemini_examples.jsonl (10), t_gists.jsonl (100), "
      f"{-(-len(h_gist) // a.gist_batch)} gist batches")

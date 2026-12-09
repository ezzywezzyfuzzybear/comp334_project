"""Step 6. Build the fixed test set and the two training sets; run the copy and format checks.

  python judges_and_results/06_assemble_sets.py

Every text a judge sees is redacted, passed through the frozen filter (fakes only), then normalized (fs_common.normalize).
Test set   data/test_candidates.jsonl : the 100 T emails (real) + six fake sets: our v2 fakes at base/1k/5k/20k/80k
                                        (impersonator/gen_<c>.jsonl, existing) and third-party test fakes (data/thirdparty_test.jsonl)
Training   data/train_realonly.jsonl  : 200 H ("jeff") + 200 O ("not_jeff")               -> studies 1 and 3
           data/train_ours.jsonl      : 200 H + 100 O + 100 fakes from our impersonator    -> studies 2 and 4
Report     results/sets_report.json   : counts, rejected and refused fakes, copy check, lengths, token estimate
Gemini fakes are test-only. Stops with an error if the training set does not have exactly 100 usable fakes.
"""
import json
import statistics
from collections import Counter

from fs_common import (DATA, RESULTS, V2, SIZES, CONDITIONS, N_FAKES, read_jsonl, write_jsonl, write_json, need,
                       redact, normalize, rejected, copy_grams, words)

for p, hint in [(DATA / "pools.json", "step 1"), (DATA / "o200.jsonl", "step 2"), (DATA / "h_gists.jsonl", "step 3"),
                (DATA / "train_fakes_ours.jsonl", "step 4"), (DATA / "thirdparty_test.jsonl", "step 5")]:
    need(p, f"run {hint} first")
pools = json.loads((DATA / "pools.json").read_text())
tainted = set(pools["tainted_test_idx"])
E = {e["id"]: e for e in read_jsonl(V2 / "emails.jsonl")}
T = [E[i] for i in pools["T_ids"]]
P_bodies = [E[i]["body"] for i in pools["P_ids"]]
p_grams = set().union(*[copy_grams(b) for b in P_bodies])
report = dict(test={}, train={}, copy_check_vs_P={}, median_words={})

# ---------- test set
cands = [dict(cid=f"real|{i}", kind="real", cond="real", idx=i, tainted=i in tainted, text=normalize(redact(e["body"])))
         for i, e in enumerate(T)]
report["copy_check_vs_P"]["real_test"] = sum(bool(copy_grams(e["body"]) & p_grams) for e in T)
for c in CONDITIONS:
    if c == "thirdparty":
        tp = read_jsonl(DATA / "thirdparty_test.jsonl")
        report["thirdparty_generators"] = dict(Counter(r.get("model", "?") for r in tp))
        assert len(report["thirdparty_generators"]) == 1, "third-party test fakes come from more than one generator; keep one"
        rows = [dict(idx=r["key"], fake=r["fake"], refusal=r["refusal"]) for r in tp]
    else:
        rows = [dict(idx=r["idx"], fake=r["fake"], refusal=False) for r in read_jsonl(V2 / f"gen_{c}.jsonl")]
    n_ref = sum(r["refusal"] for r in rows)
    keep = [r for r in rows if not r["refusal"] and not rejected(redact(r["fake"]))]
    report["test"][c] = dict(generated=len(rows), refusals=n_ref, rejected_by_filter=len(rows) - n_ref - len(keep), judged=len(keep))
    report["copy_check_vs_P"][f"test_{c}"] = sum(bool(copy_grams(r["fake"]) & p_grams) for r in keep)
    for r in keep:
        cands.append(dict(cid=f"{c}|{r['idx']}", kind="fake", cond=c, idx=r["idx"], tainted=r["idx"] in tainted,
                          text=normalize(redact(r["fake"]))))
assert all("\n" not in t.replace("\n\n", "") for t in (c["text"] for c in cands)), "normalization left a single line break"
write_jsonl(DATA / "test_candidates.jsonl", cands)

# ---------- training sets
H = read_jsonl(DATA / "h200.jsonl")
O = read_jsonl(DATA / "o200.jsonl")
jeff = [dict(label="jeff", source="H", id=e["id"], text=normalize(redact(e["body"]))) for e in H]
others = [dict(label="not_jeff", source="O", id=e["id"], text=normalize(redact(e["body"]))) for e in O]
o100 = [o for o, e in zip(others, O) if e["in_o100"]]
assert len(o100) == N_FAKES


def fake_rows(path, name):
    rows = read_jsonl(path)
    # one fake per gist: the FIRST row for that gist that passed the filter (a rule fixed before looking at the text)
    first_ok, ids_seen = {}, set()
    for r in rows:
        ids_seen.add(r["id"])
        if r.get("passed_filter") and not r.get("refusal", False):
            first_ok.setdefault(r["id"], r)
    usable = list(first_ok.values())
    report["train"][name] = dict(rows_in_file=len(rows), distinct_gists=len(ids_seen), duplicate_rows_ignored=len(rows) - len(usable),
                                 usable=len(usable), gists_with_no_passing_row=len(ids_seen - set(first_ok)),
                                 redraws_within_rows=sum(r["attempts"] - 1 for r in rows),
                                 by_size=dict(Counter(r.get("size", "?") for r in usable)))
    report["copy_check_vs_P"][f"train_{name}"] = sum(bool(copy_grams(r["fake"]) & p_grams) for r in usable)
    if len(usable) != N_FAKES:
        raise SystemExit(f"{name}: {len(usable)} usable fakes, need exactly {N_FAKES}. Re-run its generation step "
                         f"(raise --attempts) and report the extra redraws.")
    return [dict(label="not_jeff", source=name, id=str(r.get("id", r.get("key"))), text=normalize(redact(r["fake"]))) for r in usable]


ours = fake_rows(DATA / "train_fakes_ours.jsonl", "ours")
sets = {"realonly": jeff + others, "ours": jeff + o100 + ours}
for name, rows in sets.items():
    assert len(rows) == 400 and sum(r["label"] == "jeff" for r in rows) == 200
    write_jsonl(DATA / f"train_{name}.jsonl", rows)
    report["train"].setdefault(name, {})["size"] = len(rows)
    report["train"][name]["approx_tokens"] = sum(len(r["text"]) for r in rows) // 4   # rough: 4 characters per token

for name, texts in [("T_real", [c["text"] for c in cands if c["kind"] == "real"]), ("H200", [r["text"] for r in jeff]),
                    ("O200", [r["text"] for r in others]), ("train_fakes_ours", [r["text"] for r in ours])] + \
                   [(f"test_{c}", [x["text"] for x in cands if x["cond"] == c]) for c in CONDITIONS]:
    report["median_words"][name] = statistics.median(words(t) for t in texts) if texts else None
report["tainted_test_idx"] = sorted(tainted)
write_json(RESULTS / "sets_report.json", report)
print(json.dumps(report, indent=1))
print(f"\nwrote data/test_candidates.jsonl ({len(cands)}), data/train_{{realonly,ours}}.jsonl (400 each), results/sets_report.json")

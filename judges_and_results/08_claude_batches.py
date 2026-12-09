"""Step 8. Build the blinded batches for the Claude judge (studies 3-4).

  python judges_and_results/08_claude_batches.py

For each study: one examples file (its 400 labeled training emails, shuffled) and, for each of the six fake sets,
one pass of batches. A pass = the 100 real test emails + that set's fakes, in batches of --per-side real and
--per-side fake (default 20 + 20 = 40 candidates; the last batch may hold fewer fakes). Every batch re-reads the
400 examples, so bigger batches are cheaper: 20 + 20 gives 5 batches per pass, 30 per study, 60 in total. Rule: no batch holds a real email together with a fake made from its
own gist (same idx). Candidates are shuffled inside each batch and labelled C1, C2, ... The answer key stays in
_key_do_not_show_judges.json, outside the batch files; it is also the batch log.
Writes data/claude/study3/ and study4/  (examples.json, batch_<cond>_<NN>.json, _key_do_not_show_judges.json)
"""
import argparse
import json
import random

from fs_common import DATA, SEED, CONDITIONS, read_jsonl, write_json, need

ap = argparse.ArgumentParser()
ap.add_argument("--per-side", type=int, default=20, help="real (and fake) candidates per batch")
a = ap.parse_args()
STUDIES = {3: "realonly", 4: "ours"}
need(DATA / "test_candidates.jsonl", "run step 6 first")
cands = read_jsonl(DATA / "test_candidates.jsonl")
reals = [c for c in cands if c["kind"] == "real"]


def make_batches(rs, fs, rnd):
    rs, fs = rs[:], fs[:]
    rnd.shuffle(rs)
    rnd.shuffle(fs)
    nb = -(-max(len(rs), len(fs)) // a.per_side)
    groups = [[rs[k::nb], fs[k::nb]] for k in range(nb)]         # spread evenly: ~per_side real + ~per_side fake each
    for _ in range(50):                                          # repair same-idx clashes by swapping fakes
        clash = False
        for g in groups:
            ridx = {r["idx"] for r in g[0]}
            for fi, f in enumerate(g[1]):
                if f["idx"] in ridx:
                    clash = True
                    for h in groups:
                        if h is g:
                            continue
                        hr = {r["idx"] for r in h[0]}
                        for fj, f2 in enumerate(h[1]):
                            if f2["idx"] not in ridx and f["idx"] not in hr:
                                g[1][fi], h[1][fj] = f2, f
                                break
                        else:
                            continue
                        break
        if not clash:
            break
    for g in groups:
        assert not ({r["idx"] for r in g[0]} & {f["idx"] for f in g[1]}), "could not separate a real email from its own fake"
    return [g[0] + g[1] for g in groups]


for study, name in STUDIES.items():
    rnd = random.Random(SEED + study)
    sdir = DATA / "claude" / f"study{study}"
    ex = read_jsonl(DATA / f"train_{name}.jsonl")
    rnd.shuffle(ex)
    write_json(sdir / "examples.json", [{"n": i + 1, "label": r["label"], "text": r["text"]} for i, r in enumerate(ex)])
    key, nbatches = {}, 0
    for cond in CONDITIONS:
        fakes = [c for c in cands if c["cond"] == cond]
        for b, group in enumerate(make_batches(reals, fakes, rnd)):
            rnd.shuffle(group)
            bname = f"batch_{cond}_{b:02d}"
            write_json(sdir / f"{bname}.json", {"candidates": [{"label": f"C{j + 1}", "text": c["text"]} for j, c in enumerate(group)]})
            for j, c in enumerate(group):
                key[f"{bname}|C{j + 1}"] = {**{k: c[k] for k in ("cid", "kind", "cond", "idx", "tainted")}, "pass": cond}
            nbatches += 1
    write_json(sdir / "_key_do_not_show_judges.json", key)
    print(f"study {study} ({name}): {nbatches} batches, {len(key)} candidate slots -> {sdir}")

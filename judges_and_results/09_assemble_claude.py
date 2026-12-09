"""Step 9b. Check the Claude judge's outputs for one study, make retry batches, and write its scores.

  python judges_and_results/09_assemble_claude.py --study 3           # report; retry batches for anything missing
  (after retries are judged, run it again; when nothing is missing it writes results/scores_study3.jsonl)

Outputs from step 9a are read from data/claude/study<N>/out/out_<batch>.jsonl (batch = the batch file name without
"batch_"). Matching is by batch + label, never by position. score = confidence/100 when the verdict is "author",
else 1 - confidence/100, so a higher score always means "more likely the author".
"""
import argparse
import glob
import json
import re

from fs_common import DATA, RESULTS, read_jsonl, write_jsonl, write_json, need

ap = argparse.ArgumentParser()
ap.add_argument("--study", type=int, required=True, choices=[3, 4])
a = ap.parse_args()
sdir = DATA / "claude" / f"study{a.study}"
need(sdir / "_key_do_not_show_judges.json", "run step 8 first")
key = json.loads((sdir / "_key_do_not_show_judges.json").read_text())
rdir = sdir / "retry"
if (rdir / "_key_do_not_show_judges.json").exists():
    rkey = json.loads((rdir / "_key_do_not_show_judges.json").read_text())
else:
    rkey = {}

got, bad = {}, []
for f in sorted(glob.glob(str(sdir / "out" / "out_*.jsonl"))):
    bname = "batch_" + re.search(r"out_(.+)\.jsonl$", f).group(1)
    for r in read_jsonl(f):
        k = f"{bname}|{r.get('c')}"
        k = rkey[k]["orig"] if k in rkey else k
        ok = (k in key and r.get("verdict") in ("author", "not_author") and isinstance(r.get("confidence"), int)
              and 50 <= r["confidence"] <= 100)
        if ok:
            got[k] = r
        else:
            bad.append(f"{k}: {json.dumps(r)[:100]}")
missing = sorted(k for k in key if k not in got)
print(f"study {a.study}: slots {len(key)}, valid verdicts {len(got)}, missing or invalid {len(missing)}")
for b in bad[:8]:
    print("  invalid:", b)
if missing:
    rdir.mkdir(parents=True, exist_ok=True)
    texts = {}
    rk = {}
    for i in range(0, len(missing), 10):
        grp = missing[i:i + 10]
        name = f"batch_r{i // 10:02d}"
        cand = []
        for j, k in enumerate(grp):
            b, c = k.split("|")
            if b not in texts:
                texts[b] = {x["label"]: x["text"] for x in json.loads((sdir / f"{b}.json").read_text())["candidates"]}
            cand.append({"label": f"C{j + 1}", "text": texts[b][c]})
            rk[f"{name}|C{j + 1}"] = {"orig": k}
        write_json(rdir / f"{name}.json", {"candidates": cand})
    write_json(rdir / "_key_do_not_show_judges.json", rk)
    raise SystemExit(f"wrote {-(-len(missing) // 10)} retry batch(es) to {rdir}; judge them (outputs to {sdir}/out/out_r<NN>.jsonl), then re-run")
rows = []
for k, r in got.items():
    m = key[k]
    s = r["confidence"] / 100 if r["verdict"] == "author" else 1 - r["confidence"] / 100
    rows.append(dict(study=a.study, **m, score=s, verdict=r["verdict"], confidence=r["confidence"], reason=r.get("reason", ""),
                     batch=k.split("|")[0]))
write_jsonl(RESULTS / f"scores_study{a.study}.jsonl", rows)
print(f"wrote results/scores_study{a.study}.jsonl ({len(rows)} verdicts)")

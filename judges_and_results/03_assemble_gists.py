"""Step 3b. Check the Claude-written H gists and write judges_and_results/data/h_gists.jsonl.

The gists themselves are written in step 3a by Claude Sonnet 5.5 subagents in the chat session, with the
unchanged v2 prompt (impersonator/GIST_PROMPT.md), one subagent per batch file in data/h_gist_batches/.
Each subagent writes data/h_gist_out/out_<NN>.jsonl. Validation = the v2 rules (assemble_gists.py).

  python judges_and_results/03_assemble_gists.py                  # report + retry batches for anything missing
"""
import glob
import json
import re

from fs_common import DATA, read_jsonl, write_jsonl, write_json, need

BAD = re.compile(r"(\b(assistant|remind|e-?mail)\b|^let\b|\bJeff\b|\bthe sender\b)", re.I)
need(DATA / "h_gist_batches", "run step 1 first")
want = {}
for f in sorted(glob.glob(str(DATA / "h_gist_batches" / "batch_*.json"))):
    for e in json.load(open(f, encoding="utf-8")):
        want[e["id"]] = e["body"]
got, problems = {}, []
for f in sorted(glob.glob(str(DATA / "h_gist_out" / "out_*.jsonl"))):
    for r in read_jsonl(f):
        i, g = r.get("id"), (r.get("gist") or "").strip()
        n = len(g.split())
        if i not in want:
            problems.append(f"unknown id {i}")
        elif n < 3 or n > 25 or "\n" in g or BAD.search(g):
            problems.append(f"invalid gist for {i}: {g}")
        else:
            got[i] = g
missing = [i for i in want if i not in got]
print(f"wanted {len(want)}, valid {len(got)}, missing or invalid {len(missing)}")
for p in problems[:10]:
    print("  ", p)
if missing:
    rdir = DATA / "h_gist_batches_retry"
    rdir.mkdir(parents=True, exist_ok=True)
    write_json(rdir / "batch_r00.json", [{"n": j + 1, "id": i, "body": want[i]} for j, i in enumerate(missing)])
    raise SystemExit(f"wrote {rdir}/batch_r00.json; have Claude redo it (output to data/h_gist_out/out_r00.jsonl), then re-run this step")
order = [r["id"] for r in read_jsonl(DATA / "h200.jsonl") if r["gist_source"]]
write_jsonl(DATA / "h_gists.jsonl", [{"id": i, "gist": got[i]} for i in order])
print(f"wrote {DATA}/h_gists.jsonl ({len(order)} gists)")

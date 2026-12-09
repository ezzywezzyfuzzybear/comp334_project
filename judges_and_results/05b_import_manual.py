"""Step 5 (manual route). Turn the assistant's pasted replies into data/thirdparty_test.jsonl.

  python judges_and_results/05b_import_manual.py --model "ChatGPT <exact model name shown in the app>, <date>"

Reads judges_and_results/manual_third_party/out_01.txt ... out_10.txt. Each email must follow a line like "=== 12 ===" (12 = the gist number).
Checks that all 100 numbers appear exactly once. Refusals are flagged, never dropped; fakes that fail the study filter are
dropped later in step 6 and counted, exactly as for every other test fake. No redraws are done: one fake per gist.
Refuses to overwrite an existing data/thirdparty_test.jsonl (move it aside first).
"""
import argparse
import json
import re

from fs_common import FS, DATA, read_jsonl, need, rejected, redact, looks_like_refusal

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="", help="the exact assistant and model name, recorded with every fake (required unless --check)")
ap.add_argument("--check", action="store_true", help="only report what the out_*.txt files hold; write nothing")
a = ap.parse_args()
dest = DATA / "thirdparty_test.jsonl"
if not a.check and not a.model:
    raise SystemExit("give --model (or --check)")
if dest.exists() and not a.check:
    raise SystemExit(f"{dest} already exists: move it aside first (one generator only)")
gists = {g["idx"]: g["gist"] for g in read_jsonl(DATA / "t_gists.jsonl")}
got, problems = {}, []
files = sorted((FS / "manual_third_party").glob("out_*.txt"))
need(files[0] if files else FS / "manual_third_party" / "out_01.txt", "save the assistant's replies as out_01.txt ... out_10.txt first")
for f in files:
    parts = re.split(r"(?m)^\s*=== (\d+) ===\s*$", f.read_text(encoding="utf-8"))
    for k in range(1, len(parts) - 1, 2):
        key, text = int(parts[k]), parts[k + 1].strip()
        if key in got:
            problems.append(f"gist {key} appears twice (second time in {f.name})")
        elif key not in gists:
            problems.append(f"{f.name}: unknown gist number {key}")
        else:
            got[key] = text
missing = sorted(set(gists) - set(got))
if missing:
    problems.append(f"missing gists: {missing}")
if a.check:
    nb = sum("\n\n" in t for t in got.values())
    print(f"check: {len(got)} of {len(gists)} gists present; {nb} contain a blank line; missing: {missing if len(missing) < 40 else str(len(missing)) + ' gists'}")
    print("problems:", problems or "none")
    raise SystemExit(0)
if problems:
    raise SystemExit("not written, fix first:\n  " + "\n  ".join(problems))
def paragraphs(raw):
    """The assistant puts one paragraph per line and does not hard-wrap, so every non-empty line becomes a paragraph (blank lines it wrote are
    kept as paragraph breaks) and a two-line sign-off ("Best," + name) stays together, as in real email. The raw text is stored beside it."""
    lines = [x.strip() for x in raw.split("\n") if x.strip()]
    sig = []
    if len(lines) >= 3 and lines[-2].endswith(",") and len(lines[-2].split()) <= 3 and len(lines[-1].split()) <= 3:
        sig = ["\n".join(lines[-2:])]
        lines = lines[:-2]
    out = "\n\n".join(lines + sig)
    return out, out != raw


with open(dest, "w", encoding="utf-8") as out:
    for key in sorted(got):
        raw = got[key]
        t, changed = paragraphs(raw)
        ref = looks_like_refusal(t)
        out.write(json.dumps(dict(split="test", key=key, gist=gists[key], model=a.model, fake=t, raw_fake=raw, paragraphs_inferred=changed, refusal=ref,
                                  passed_filter=(not ref) and not rejected(redact(t)), attempts=1, n_refusals=int(ref), all_attempts=[dict(text=t, refusal=ref)])) + "\n")
rows = read_jsonl(dest)
nb = sum(("\n\n" in r["fake"]) for r in rows)
print(f"formatting check: {nb} of {len(rows)} fakes contain a blank line between paragraphs "
      f"(real emails usually do; if this is far lower, the assistant's formatting differs from real email: report it, risk X2)")
print(f"wrote {dest}: {len(rows)} fakes, {sum(r['refusal'] for r in rows)} refusals, {sum(not r['passed_filter'] for r in rows)} fail the filter (dropped in step 6)")

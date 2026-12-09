"""Step 2. Pick 200 other senders' emails (pool O), length-matched to the 200 H emails.

  python judges_and_results/02_build_others.py                       # reads the Enron corpus through `datasets` (cached)
  python judges_and_results/02_build_others.py --corpus-jsonl FILE   # or a local copy (columns owner, mailbox, path, x_folder, subject, body)

Uses prep_enron.py's own cleaning (sent mail only, quotes and forwards cut, addresses/URLs/phones redacted).
Drops any email sharing a 12-word run with any Jeff email (so quoted Jeff text cannot leak in as "not Jeff").
At most --per-sender emails from one sender, so no single sender dominates.
Writes judges_and_results/data/o200.jsonl (id, owner, body, in_o100). The 100 with in_o100=true are used in studies 2, 3, 5, 6.
"""
import argparse
import bisect
import hashlib
import json
import random
import sys
from collections import defaultdict

from fs_common import ROOT, DATA, V2, SEED, N_OTHERS, N_FAKES, read_jsonl, write_jsonl, need, grams, words

sys.path.insert(0, str(ROOT))
from prep_enron import usable  # noqa: E402  (the study's own cleaning)

ap = argparse.ArgumentParser()
ap.add_argument("--author", default="dasovich-j")
ap.add_argument("--corpus-jsonl", default="")
ap.add_argument("--reservoir", type=int, default=150, help="emails kept per sender before matching")
ap.add_argument("--per-sender", type=int, default=5, help="max emails per sender in O")
ap.add_argument("--min-words", type=int, default=15)
ap.add_argument("--max-words", type=int, default=400)
ap.add_argument("--seed", type=int, default=SEED)
a = ap.parse_args()
rnd = random.Random(a.seed)

need(DATA / "h200.jsonl", "run step 1 first")
h200 = read_jsonl(DATA / "h200.jsonl")
jeff_grams = set().union(*[grams(e["body"]) for e in read_jsonl(V2 / "emails.jsonl")])


def rows():
    if a.corpus_jsonl:
        for l in open(a.corpus_jsonl, encoding="utf-8"):
            if l.strip():
                yield json.loads(l)
    else:
        from prep_enron import load_ds
        yield from load_ds()


res, seen_n, seen_hash, n_rows = defaultdict(list), defaultdict(int), set(), 0
for r in rows():
    n_rows += 1
    owner = r.get("owner")
    if owner == a.author:
        continue
    u = usable(r, a.min_words, a.max_words)
    if not u:
        continue
    body = u[1]
    h = hashlib.md5(body.encode()).hexdigest()
    if h in seen_hash:
        continue
    seen_hash.add(h)
    seen_n[owner] += 1
    if len(res[owner]) < a.reservoir:
        res[owner].append(body)
    else:
        j = rnd.randrange(seen_n[owner])
        if j < a.reservoir:
            res[owner][j] = body
print(f"scanned {n_rows:,} rows; {len(res)} other senders")

cand = [(words(b), o, b) for o in sorted(res) for b in res[o] if not (grams(b) & jeff_grams)]
cand.sort(key=lambda x: (x[0], x[1], x[2]))
keys = [c[0] for c in cand]
used, per = set(), defaultdict(int)
out = []
for e in h200:                                  # one length-matched other-sender email per H email
    w = words(e["body"])
    i = bisect.bisect_left(keys, w)
    pick = None
    for d in range(len(cand)):
        for j in (i - d, i + d):
            if 0 <= j < len(cand) and j not in used and per[cand[j][1]] < a.per_sender:
                pick = j
                break
        if pick is not None:
            break
    if pick is None:
        raise SystemExit("ran out of other-sender emails; raise --reservoir or --per-sender")
    used.add(pick)
    per[cand[pick][1]] += 1
    out.append(cand[pick])
if len(out) != N_OTHERS:
    raise SystemExit(f"expected {N_OTHERS} other-sender emails, got {len(out)}")
o100 = set(rnd.sample(range(len(out)), N_FAKES))
write_jsonl(DATA / "o200.jsonl", [{"id": hashlib.md5(b.encode()).hexdigest()[:16], "owner": o, "body": b, "in_o100": i in o100}
                                  for i, (_, o, b) in enumerate(out)])
print(f"wrote {DATA}/o200.jsonl: {len(out)} emails from {len(per)} senders; median words "
      f"{sorted(x[0] for x in out)[len(out) // 2]} vs H {sorted(words(e['body']) for e in h200)[len(h200) // 2]}")

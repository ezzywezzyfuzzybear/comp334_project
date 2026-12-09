#!/usr/bin/env python3
"""
prep_enron.py - turn ONE Enron employee's sent mail into MLX-LM training data.

Two commands:

  python prep_enron.py inspect
      Downloads the dataset (first run only, ~2.7 GB), prints the column names,
      a few folder paths (no email text), and a ranked table of employees by how
      many words of cleaned SENT mail they have. Use it to pick your author.

  python prep_enron.py build --owner <owner-id> --sizes 2000,10000,40000,all
      Builds one folder per size (data_2000/, data_10000/, ...). Each has
      train.jsonl, valid.jsonl, test.jsonl. The training sets are NESTED
      (the 2000-word set is contained in the 10000-word set, etc.), and the
      valid/test sets are IDENTICAL across sizes so the results are comparable.

Cleaning: drops quoted replies and forwards (so only the author's own words
remain), removes duplicates, and redacts email addresses, URLs and phone numbers.
Names inside the text are NOT redacted automatically - see the printed reminder.
"""
import argparse
import hashlib
import json
import math
import random
import re
from collections import defaultdict
from pathlib import Path

DATASET = "dpdl-benchmark/enron-maildir"
COLS = ["owner", "mailbox", "path", "x_folder", "from_address", "subject", "date_iso", "body"]

# Text after any of these markers is someone else's words (quoted reply / forward).
QUOTE_MARKERS = [
    re.compile(r"-{2,}\s*Original Message\s*-{2,}", re.I),
    re.compile(r"-{2,}\s*Forwarded by", re.I),
    re.compile(r"^\s*On .{5,80} wrote:\s*$", re.I | re.M),
    re.compile(r"^\s*From:\s.+\n\s*(Sent|To|Date):", re.I | re.M),
]
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
URL_RE = re.compile(r"https?://\S+|www\.\S+")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\d)")
SUBJECT_PREFIX_RE = re.compile(r"^\s*((re|fw|fwd)\s*:\s*)+", re.I)


# Lotus-Notes style quoting has no "Original Message" marker: it just pastes
#   <Name> / <date time> / To: ... / cc: ... / Subject: ...   into the body.
HEADER_LINE_RE = re.compile(r"^[ \t]*(to|cc|bcc|from|subject)[ \t]*:", re.I | re.M)
DATE_LINE_RE = re.compile(r"\d{1,2}/\d{1,2}/\d{2,4}|\d{1,2}:\d{2}\s*(am|pm)?", re.I)


# "<Name>  07/06/2001 02:08 PM  To: ..." - the date/time stamp immediately followed by "To:".
# It can be split across lines OR flattened onto one line, so allow any whitespace between.
NOTES_RE = re.compile(r"\d{1,2}/\d{1,2}/\d{2,4}\s+\d{1,2}:\d{2}\s*[AP]M\s+to\s*:", re.I)


def has_quote_header(text):
    return bool(HEADER_LINE_RE.search(text) or NOTES_RE.search(text))


def cut_notes_quote(text):
    """Cut at the line that holds a Notes-style 'date time To:' stamp, plus the name line above it."""
    m = NOTES_RE.search(text)
    if not m:
        return text
    line_start = text.rfind("\n", 0, m.start()) + 1
    head = text[:line_start]
    if text[line_start:m.start()].strip() == "":  # date alone on its line -> name is the line above
        lines = head.rstrip().split("\n")
        if lines and len(lines[-1].split()) <= 5 and not lines[-1].rstrip().endswith((".", "?", "!", ",")):
            lines.pop()
        head = "\n".join(lines)
    return head


def strip_trailing_attribution(text):
    """After cutting at a header block, drop the '<Name> / <date time>' lines just above it."""
    lines = text.rstrip().split("\n")
    removed = False
    while lines and len(lines[-1]) < 60 and DATE_LINE_RE.search(lines[-1]):
        lines.pop()
        removed = True
        while lines and not lines[-1].strip():
            lines.pop()
    if removed and lines and len(lines[-1].split()) <= 5 \
            and not lines[-1].rstrip().endswith((".", "?", "!", ",")):
        lines.pop()  # the quoted person's name line
    return "\n".join(lines)


def clean_body(text):
    """Keep only the author's own new text, with identifiers redacted."""
    if not text:
        return ""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    cut = len(text)
    for pat in QUOTE_MARKERS:
        m = pat.search(text)
        if m:
            cut = min(cut, m.start())
    text = text[:cut]
    text = cut_notes_quote(text)
    m = HEADER_LINE_RE.search(text)
    if m:
        text = strip_trailing_attribution(text[:m.start()])
    text = "\n".join(l for l in text.split("\n") if not l.lstrip().startswith(">"))
    text = EMAIL_RE.sub("[EMAIL]", text)
    text = URL_RE.sub("[URL]", text)
    text = PHONE_RE.sub("[PHONE]", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def clean_subject(subject):
    return SUBJECT_PREFIX_RE.sub("", subject or "").strip()


def is_forward(subject):
    return bool(re.match(r"^\s*(fw|fwd)\s*:", subject or "", re.I))


SENT_RE = re.compile(r"(^|[/\\_ '])sent($|[/\\_ '])", re.I)  # "sent", "sent_items", "_sent_mail", "'Sent Mail"


def is_sent(row):
    # whole-word match, so folders like "presentations" or "consent" don't count
    for key in ("path", "x_folder", "mailbox"):
        if SENT_RE.search(str(row.get(key) or "")):
            return True
    return False


def words(text):
    return len(text.split())


def email_id(body):
    return hashlib.md5(body.encode()).hexdigest()[:16]


GIST_PREFIX = "Write an email that says: "


def make_example(subject, body, gist=None):
    """With a gist, the prompt describes what the email is about (and, at attack time, what the
    attacker wants). Without one, falls back to the old subject-line prompt."""
    if gist:
        prompt = f"{GIST_PREFIX}{gist}"
    else:
        prompt = f"Write an email with the subject: {subject}" if subject else "Write an email."
    return {"messages": [{"role": "user", "content": prompt},
                         {"role": "assistant", "content": body}]}


def load_ds():
    from datasets import load_dataset
    ds = load_dataset(DATASET, split="train")
    missing = [c for c in ("owner", "body", "subject") if c not in ds.column_names]
    if missing:
        raise SystemExit(f"Expected columns {missing} not found. Columns are: {ds.column_names}")
    return ds.select_columns([c for c in COLS if c in ds.column_names])


def usable(row, min_words, max_words):
    """Return (subject, body) if this row is a clean sent email, else None."""
    if not is_sent(row) or is_forward(row.get("subject")):
        return None
    body = clean_body(row.get("body"))
    n = words(body)
    if n < min_words or n > max_words:
        return None
    return clean_subject(row.get("subject")), body


# ----------------------------------------------------------------------------
def cmd_inspect(a, ds=None):
    ds = ds if ds is not None else load_ds()
    print("Columns:", ds.column_names, "| rows:", len(ds))
    print("\nSample folder info (no email text):")
    for i in range(min(5, len(ds))):
        r = ds[i]
        print({k: r.get(k) for k in ("owner", "mailbox", "path", "x_folder")})

    stats = defaultdict(lambda: [0, 0])  # owner -> [emails, words]
    seen = defaultdict(set)
    sent_rows = 0
    n = len(ds) if not a.limit else min(a.limit, len(ds))
    for i in range(n):
        r = ds[i]
        u = usable(r, a.min_words, a.max_words)
        if u is None:
            continue
        sent_rows += 1
        h = hashlib.md5(u[1].encode()).hexdigest()
        if h in seen[r["owner"]]:
            continue
        seen[r["owner"]].add(h)
        stats[r["owner"]][0] += 1
        stats[r["owner"]][1] += words(u[1])

    print(f"\nUsable sent emails (before de-duplication): {sent_rows}")
    if sent_rows == 0:
        print("WARNING: found 0 sent emails. The 'sent' folder detection may not match this "
              "dataset's folder names. Share the 'Sample folder info' lines above.")
    print(f"\nTop employees by cleaned sent words (min {a.min_words}, max {a.max_words} words/email):")
    print(f"{'owner':<24}{'emails':>8}{'words':>10}")
    for owner, (e, w) in sorted(stats.items(), key=lambda kv: -kv[1][1])[:25]:
        print(f"{owner:<24}{e:>8}{w:>10}")


def cmd_build(a, ds=None):
    ds = ds if ds is not None else load_ds()
    examples, seen = [], set()
    for r in ds.filter(lambda o: o == a.owner, input_columns=["owner"]):
        u = usable(r, a.min_words, a.max_words)
        if u is None:
            continue
        h = hashlib.md5(u[1].encode()).hexdigest()
        if h in seen:
            continue
        seen.add(h)
        examples.append(u)
    if not examples:
        raise SystemExit(f"No usable sent emails for owner '{a.owner}'. Run 'inspect' to see valid owner ids.")

    rng = random.Random(a.seed)
    rng.shuffle(examples)
    n_hold = max(1, min(a.holdout, len(examples) // 10))
    n_test = max(1, min(a.test_n or n_hold, len(examples) // 5))
    # With --test-n unset this is identical to the old split (test, then valid, then pool).
    test, valid = examples[:n_test], examples[n_test:n_test + n_hold]
    pool = examples[n_test + n_hold:]

    gists = {}
    if a.gists:
        with open(a.gists) as f:
            for line in f:
                r = json.loads(line)
                gists[r["id"]] = r["gist"]
        missing = sum(1 for _, b in examples if email_id(b) not in gists)
        if missing:
            raise SystemExit(f"{missing} of {len(examples)} emails have no gist in {a.gists}. "
                             f"Re-run gist_emails.py (it resumes where it stopped).")
        print(f"Using gist prompts from {a.gists}.")

    out_root = Path(a.out)
    out_root.mkdir(parents=True, exist_ok=True)
    with open(out_root / "emails.jsonl", "w") as f:  # input for gist_emails.py
        for split, rows in (("test", test), ("valid", valid), ("pool", pool)):
            for subj, body in rows:
                f.write(json.dumps({"id": email_id(body), "split": split,
                                    "subject": subj, "body": body}) + "\n")
    pool_words = sum(words(b) for _, b in pool)
    leftover = sum(1 for _, b in examples if has_quote_header(b))
    print(f"Sanity check: {leftover} of {len(examples)} cleaned emails still contain quoted-thread headers "
          f"(should be 0).")
    print(f"{a.owner}: {len(examples)} usable emails. Held out {n_hold} valid + {n_test} test. "
          f"Training pool: {len(pool)} emails, {pool_words} words.")

    for token in a.sizes.split(","):
        token = token.strip()
        target = pool_words if token == "all" else int(token)
        if target > pool_words:
            print(f"  skipping {token}: pool only has {pool_words} words")
            continue
        chosen, total = [], 0
        for subj, body in pool:  # same shuffled order => sets are nested
            if total >= target:
                break
            chosen.append((subj, body))
            total += words(body)
        d = out_root / f"data_{token}"
        d.mkdir(parents=True, exist_ok=True)
        for name, rows in (("train", chosen), ("valid", valid), ("test", test)):
            with open(d / f"{name}.jsonl", "w") as f:
                for subj, body in rows:
                    f.write(json.dumps(make_example(subj, body, gists.get(email_id(body)))) + "\n")
        iters = math.ceil(len(chosen) * a.epochs / a.batch_size)
        print(f"  {d}: {len(chosen)} emails, {total} words -> suggested --iters {iters} "
              f"(~{a.epochs} passes at batch size {a.batch_size})")

    print("\nREMINDER: emails/URLs/phones are redacted, but personal NAMES in the text are not. "
          "Review the .jsonl files and redact names before sharing examples in your report or slides.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("inspect", "build"):
        s = sub.add_parser(name)
        s.add_argument("--min-words", type=int, default=15)
        s.add_argument("--max-words", type=int, default=400)
    sub.choices["inspect"].add_argument("--limit", type=int, default=0, help="only scan first N rows (quick test)")
    b = sub.choices["build"]
    b.add_argument("--owner", required=True)
    b.add_argument("--sizes", default="2000,10000,40000,all")
    b.add_argument("--out", default=".")
    b.add_argument("--holdout", type=int, default=40, help="emails each for valid and test")
    b.add_argument("--test-n", type=int, default=0, help="test emails (default: same as --holdout)")
    b.add_argument("--gists", default="", help="gists.jsonl from gist_emails.py; switches prompts to gist format")
    b.add_argument("--seed", type=int, default=42)
    b.add_argument("--epochs", type=int, default=3)
    b.add_argument("--batch-size", type=int, default=4)
    a = p.parse_args()
    {"inspect": cmd_inspect, "build": cmd_build}[a.cmd](a)


if __name__ == "__main__":
    main()

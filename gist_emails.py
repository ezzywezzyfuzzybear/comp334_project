"""Write a one-sentence gist for every email in emails.jsonl, using the local base model.

emails.jsonl is written by `prep_enron.py build`. Run this once per author; every training size
(and the valid/test sets) then uses the same gists, so the sets stay nested and comparable.

Usage (project folder, venv active):
  python gist_emails.py --emails ./study/emails.jsonl --out ./study/gists.jsonl
It resumes if interrupted (skips ids already in --out). Then rebuild with
  python prep_enron.py build ... --gists ./study/gists.jsonl

The base model is used WITHOUT any adapter: no data leaves your machine, and the gists don't
carry the author's style. Spot-check about 20 of them by eye before training on them.
"""
import argparse, json, os, re
from mlx_lm import load, generate
from mlx_lm.sample_utils import make_sampler

INSTRUCTION = (
    "Below is an email. Write ONE short sentence (at most 25 words) in the imperative that says "
    "what the sender is telling, asking, or sending, and to whom if the email names them. "
    "Start with a varied verb such as Tell, Ask, Confirm, Send, Thank, Request, Explain, Suggest, Update, Approve, Forward, Schedule; never start with 'Let'. {sender_note}"
    "Never use the words 'assistant', 'remind', or 'email'. Do not quote the email. "
    "Output only the sentence.\n\n"
    "Example 1\nEmail: Bob: Can you send me the Q3 numbers before the call? Thanks. Mary\n"
    "Sentence: Ask Bob to send the Q3 numbers before the call.\n\n"
    "Example 2\nEmail: FYI - the lawyers signed the lease this morning.\n"
    "Sentence: Tell the group the lawyers signed the lease this morning.\n\n"
    "Now the real one.\nEmail:\n{body}\nSentence:")

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="mlx-community/Llama-3.2-3B-Instruct-4bit")
ap.add_argument("--emails", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--sender", default="", help="author's full name, e.g. 'Sara Shackleton'; stops gists naming the author as the recipient")
ap.add_argument("--limit", type=int, default=0, help="only do the first N emails (quick check; use a scratch --out)")
args = ap.parse_args()

done = set()
if os.path.exists(args.out):
    done = {json.loads(l)["id"] for l in open(args.out)}
rows = [json.loads(l) for l in open(args.emails)]
todo = [r for r in rows if r["id"] not in done]
if args.limit:
    todo = todo[: args.limit]
print(f"{len(rows)} emails, {len(done)} already done, {len(todo)} to do")

model, tok = load(args.model)
sampler = make_sampler(temp=0.0)  # greedy: reproducible


BAD = re.compile(r"(\b(assistant|remind|e-?mail)\b|^let\b)", re.I)
SENDER_NOTE = "The sender is {name}; never name {name} as the recipient. "


def clean(g, fallback):
    g = g.strip().split("\n")[0].strip().strip('"').strip()
    g = re.sub(r"^(instruction|gist)\s*:\s*", "", g, flags=re.I)
    if len(g.split()) < 3 or len(g.split()) > 40 or BAD.search(g):
        return None
    return g


note = SENDER_NOTE.format(name=args.sender) if args.sender else ""
n_fallback = 0
with open(args.out, "a") as f:
    for i, r in enumerate(todo):
        chat = tok.apply_chat_template(
            [{"role": "user", "content": INSTRUCTION.format(body=r["body"], sender_note=note)}],
            add_generation_prompt=True, tokenize=False)
        g = None
        for attempt in range(3):  # greedy first, then low-temperature retries if the output is unusable
            samp = make_sampler(temp=0.0 if attempt == 0 else 0.4)
            g = clean(generate(model, tok, prompt=chat, max_tokens=60, sampler=samp), None)
            if g:
                break
        if not g:
            n_fallback += 1
            g = f"Write a message about {r['subject']}" if r.get("subject") else "Write a short work message"
        f.write(json.dumps({"id": r["id"], "gist": g}) + "\n")
        f.flush()
        if (i + 1) % 100 == 0:
            print(f"  {i + 1}/{len(todo)}  (fallbacks so far: {n_fallback})")
print(f"done, fallbacks: {n_fallback}")

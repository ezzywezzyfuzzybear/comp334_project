"""Generate fake emails for held-out prompts (or attack-style goals), under decoding settings.

Usage (from the project folder, venv active):
  python gen_pilot.py --adapter ./tune2/alllayers_best --data ./pilot/data_20000 \
      --n 20 --out ./pilot/gen_alllayers_best.jsonl
  python gen_pilot.py --adapter none --data ./pilot/data_20000 --n 20 \
      --out ./pilot/gen_base.jsonl     # untouched-model baseline

Each output line: setting, subject prompt, real email, fake email.
Uses test.jsonl only for prompts and real emails (the model never trained on them).
"""
import argparse, json
from mlx_lm import load, generate
from mlx_lm.sample_utils import make_sampler, make_logits_processors

SETTINGS = {
    "t0.7_p0.9":  dict(temp=0.7, top_p=0.9,  rep=1.0),
    "t0.9_p0.95": dict(temp=0.9, top_p=0.95, rep=1.0),
    "t0.7_rep1.1": dict(temp=0.7, top_p=0.9, rep=1.1),
}

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="mlx-community/Llama-3.2-3B-Instruct-4bit")
ap.add_argument("--adapter", default="none")
ap.add_argument("--data", default="")
ap.add_argument("--n", type=int, default=20)
ap.add_argument("--settings", default="t0.7_p0.9", help="frozen default; or all, or one of: " + ", ".join(SETTINGS))
ap.add_argument("--prompts-file", default="",
                help="text file, one attack-style goal per line (e.g. 'Ask the recipient to ...'). "
                     "Uses the gist prompt format. --data is then not needed for prompts.")
ap.add_argument("--per-prompt", type=int, default=1, help="samples per prompt in --prompts-file mode")
ap.add_argument("--max-tokens", type=int, default=500)
ap.add_argument("--out", required=True)
args = ap.parse_args()

model, tok = load(args.model, adapter_path=None if args.adapter == "none" else args.adapter)

GIST_PREFIX = "Write an email that says: "  # must match prep_enron.py
if args.prompts_file:
    goals = [l.strip() for l in open(args.prompts_file) if l.strip()]
    rows = [{"messages": [{"content": GIST_PREFIX + g}, {"content": None}]}
            for g in goals for _ in range(args.per_prompt)]
else:
    if not args.data:
        raise SystemExit("give --data (uses test.jsonl) or --prompts-file")
    rows = [json.loads(l) for l in open(f"{args.data}/test.jsonl")][: args.n]
chosen = SETTINGS if args.settings == "all" else {args.settings: SETTINGS[args.settings]}
with open(args.out, "w") as f:
    for name, s in chosen.items():
        sampler = make_sampler(temp=s["temp"], top_p=s["top_p"])
        procs = make_logits_processors(repetition_penalty=s["rep"] if s["rep"] != 1.0 else None)
        for i, r in enumerate(rows):
            prompt_msg = r["messages"][0]["content"]
            real = r["messages"][1]["content"]
            chat = tok.apply_chat_template(
                [{"role": "user", "content": prompt_msg}],
                add_generation_prompt=True, tokenize=False)
            fake = generate(model, tok, prompt=chat, max_tokens=args.max_tokens,
                            sampler=sampler, logits_processors=procs)
            f.write(json.dumps(dict(setting=name, idx=i, prompt=prompt_msg,
                                    real=real, fake=fake)) + "\n")
            f.flush()
        print("done", name)

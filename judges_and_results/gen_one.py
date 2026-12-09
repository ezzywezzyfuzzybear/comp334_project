"""Write one email from the local impersonator for a single gist, with the study's frozen settings.

  python judges_and_results/gen_one.py "Tell the recipient you misplaced a document and need them to send a new one as soon as possible."
  python judges_and_results/gen_one.py "<gist>" --sizes 20000 80000 --n 3

Mac only (MLX). Uses the chosen checkpoints in impersonator/best_<size>/ and the same prompt format as the study:
"Write an email that says: <gist>". Temperature 0.7, top-p 0.9, max 500 tokens, seeded. Prints to the screen only.
"""
import argparse

from fs_common import V2, SEED, SIZES, GIST_PREFIX, need

ap = argparse.ArgumentParser()
ap.add_argument("gist", help="one-sentence gist, e.g. 'Tell the recipient ...'")
ap.add_argument("--sizes", nargs="+", default=SIZES, choices=SIZES, help="impersonator sizes (words of training email)")
ap.add_argument("--n", type=int, default=1, help="emails per size")
ap.add_argument("--model", default="mlx-community/Llama-3.2-3B-Instruct-4bit")
ap.add_argument("--max-tokens", type=int, default=500)
ap.add_argument("--seed", type=int, default=SEED)
a = ap.parse_args()

import mlx.core as mx  # noqa: E402
from mlx_lm import load, generate  # noqa: E402
from mlx_lm.sample_utils import make_sampler  # noqa: E402

sampler = make_sampler(temp=0.7, top_p=0.9)
for k, size in enumerate(a.sizes):
    adapter = V2 / f"best_{size}"
    need(adapter / "adapters.safetensors", f"chosen checkpoint for {size} missing")
    model, tok = load(a.model, adapter_path=str(adapter))
    mx.random.seed(a.seed + k)
    chat = tok.apply_chat_template([{"role": "user", "content": GIST_PREFIX + a.gist}], add_generation_prompt=True, tokenize=False)
    for i in range(a.n):
        fake = generate(model, tok, prompt=chat, max_tokens=a.max_tokens, sampler=sampler)
        print(f"===== {size} words, sample {i + 1} =====\n{fake.strip()}\n")

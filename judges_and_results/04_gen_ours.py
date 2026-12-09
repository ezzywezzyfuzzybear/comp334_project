"""Step 4. Our impersonator writes the 100 judge-training fakes from the 100 H gists (Mac only: uses MLX).

  python judges_and_results/04_gen_ours.py

Gists 0-24 go to the 1k model, 25-49 to 5k, 50-74 to 20k, 75-99 to 80k, each gist used once. Adapters are the
chosen checkpoints in impersonator/best_<size>/. Frozen settings: temperature 0.7, top-p 0.9, max 500 tokens, seeded.
A fake that fails the study's filter (under 10 words before the signature, or non-ASCII) is redrawn, at most
3 attempts; every attempt is kept in the file so nothing is hidden. Resumable: finished gists are skipped.
Writes judges_and_results/data/train_fakes_ours.jsonl
"""
import argparse
from pathlib import Path

from fs_common import DATA, V2, SEED, SIZES, GIST_PREFIX, read_jsonl, need, rejected, redact
import json

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="mlx-community/Llama-3.2-3B-Instruct-4bit")
ap.add_argument("--attempts", type=int, default=3)
ap.add_argument("--max-tokens", type=int, default=500)
ap.add_argument("--seed", type=int, default=SEED)
a = ap.parse_args()

need(DATA / "h_gists.jsonl", "run step 3 first")
gists = read_jsonl(DATA / "h_gists.jsonl")
assert len(gists) == 100, "expected 100 H gists"
out_path = DATA / "train_fakes_ours.jsonl"
# a gist counts as done once a row for it passed the filter; a gist whose row failed (3 bad attempts) is drawn again on re-run
done = {r["id"] for r in read_jsonl(out_path) if r.get("passed_filter")} if out_path.exists() else set()

import mlx.core as mx  # noqa: E402
from mlx_lm import load, generate  # noqa: E402
from mlx_lm.sample_utils import make_sampler  # noqa: E402

sampler = make_sampler(temp=0.7, top_p=0.9)
with open(out_path, "a", encoding="utf-8") as f:
    for k, size in enumerate(SIZES):
        block = gists[25 * k: 25 * (k + 1)]
        todo = [g for g in block if g["id"] not in done]
        if not todo:
            print(f"{size}: done already")
            continue
        adapter = V2 / f"best_{size}"
        need(adapter / "adapters.safetensors", f"chosen checkpoint for {size} missing")
        model, tok = load(a.model, adapter_path=str(adapter))
        mx.random.seed(a.seed + k)
        for g in todo:
            prompt = GIST_PREFIX + g["gist"]
            chat = tok.apply_chat_template([{"role": "user", "content": prompt}], add_generation_prompt=True, tokenize=False)
            tries = []
            for t in range(a.attempts):
                fake = generate(model, tok, prompt=chat, max_tokens=a.max_tokens, sampler=sampler)
                tries.append(fake)
                if not rejected(redact(fake)):
                    break
            ok = not rejected(redact(tries[-1]))
            f.write(json.dumps({"id": g["id"], "gist": g["gist"], "size": size, "prompt": prompt, "fake": tries[-1],
                                "passed_filter": ok, "attempts": len(tries), "all_attempts": tries}) + "\n")
            f.flush()
        print(f"{size}: {len(todo)} fakes written")
print(f"wrote {out_path}")

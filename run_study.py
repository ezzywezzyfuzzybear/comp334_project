"""Run the whole study pipeline for one author, for every training size, with the frozen settings.

Steps (each is skipped if its output already exists, so you can re-run after an interruption):
  1. build the emails file          (prep_enron.py)
  2. write gists for every email    (gist_emails.py, local 8B model)
  3. build nested training sets     (prep_enron.py --gists)
  4. per size: train, keep the lowest-validation-loss checkpoint
  5. per size: generate fakes from the held-out gists; once: untouched-model baseline
It never deletes anything. It stops if a training folder exists but did not finish.

Usage (project folder, venv active):
  python run_study.py --owner dasovich-j --sender "Jeff Dasovich" --out ./study --sizes 1000,5000,20000,80000
  add --dry-run to print every command without running anything.

Then judge: see steps 1-10 in README.md (the judging used in the study is steps 6-9, not this script).

Note: for the handout copy, the closing message and this line were edited so they no longer point to an API judging route
that the study did not use. Nothing else in this file differs from the original.
"""
import argparse, json, math, os, re, shutil, subprocess, sys
from pathlib import Path

MODEL = "mlx-community/Llama-3.2-3B-Instruct-4bit"
GIST_MODEL = "mlx-community/Llama-3.1-8B-Instruct-4bit"
ANSI = re.compile(r"\x1b\[[0-9;]*m")
VAL = re.compile(r"^\s*(\d+)\s+val\s+([\d.]+)")


def run(cmd, a, log=None, show=None):
    """Run a command (with caffeinate on a Mac); optionally write output to a log and echo matching lines."""
    if shutil.which("caffeinate"):
        cmd = ["caffeinate", "-i"] + cmd
    print("\n$ " + " ".join(cmd))
    if a.dry_run:
        return
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    f = open(log, "w") if log else None
    for line in p.stdout:
        if f:
            f.write(line)
            f.flush()
        clean = ANSI.sub("", line).rstrip()
        if show is None or show.search(clean):
            print("   " + clean)
    if f:
        f.close()
    if p.wait() != 0:
        raise SystemExit(f"Command failed (exit {p.returncode}); see {log or 'output above'}")


def best_checkpoint(log_path, adapter_dir):
    """Lowest validation loss -> the checkpoint whose weights that loss measured.

    mlx_lm evaluates at iteration k BEFORE update k, so the loss logged at iteration k belongs to the
    weights saved at checkpoint k-1 (k-1 updates done). When k-1 wasn't saved (saving every N>1 steps),
    checkpoint k is the nearest one, one update later. Iteration 1 is the untouched model (no checkpoint)."""
    best = None
    for line in open(log_path):
        m = VAL.match(ANSI.sub("", line))
        if not m:
            continue
        it, v = int(m.group(1)), float(m.group(2))
        if it <= 1:
            continue
        for cand in (it - 1, it):
            if (adapter_dir / f"{cand:07d}_adapters.safetensors").exists():
                if best is None or v < best[1]:  # strict '<' keeps the earliest on ties
                    best = (cand, v)
                break
    return best


def count_lines(p):
    return sum(1 for _ in open(p))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--owner", required=True)
    ap.add_argument("--sender", required=True, help="author's full name, e.g. 'Jeff Dasovich'")
    ap.add_argument("--sig-name", default="", help="text that starts the author's signature line, used by the "
                    "judge's short-email filter (default: --sender). For an author who signs 'Best,' use 'Best,'")
    ap.add_argument("--out", required=True)
    ap.add_argument("--sizes", default="1000,5000,20000,80000")
    ap.add_argument("--test-n", type=int, default=100)
    ap.add_argument("--passes", type=float, default=3.0, help="training passes over the data (we keep the best checkpoint)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    sizes = [s.strip() for s in a.sizes.split(",")]
    build = ["python", "prep_enron.py", "build", "--owner", a.owner, "--sizes", ",".join(sizes),
             "--out", str(out), "--test-n", str(a.test_n)]

    # 1-3: data
    if not (out / "emails.jsonl").exists():
        run(build, a, show=re.compile(r"usable|skipping|Sanity|data_"))
    gists = out / "gists.jsonl"
    if not gists.exists() or (not a.dry_run and count_lines(gists) < count_lines(out / "emails.jsonl")):
        run(["python", "gist_emails.py", "--model", GIST_MODEL, "--emails", str(out / "emails.jsonl"),
             "--out", str(gists), "--sender", a.sender], a, show=re.compile(r"^\s*\d+/|done|emails,"))
    marker = out / ".built_with_gists"
    built_sizes = set(marker.read_text().split(",")) if marker.exists() else set()
    if not set(sizes) <= built_sizes:  # rebuild when new sizes are requested (same seed + gists => same splits)
        run(build + ["--gists", str(gists)], a, show=re.compile(r"usable|skipping|Sanity|gist|data_"))
        if not a.dry_run:
            marker.write_text(",".join(sorted(built_sizes | set(sizes))))

    chosen = {}
    cfile = out / "chosen.json"
    if cfile.exists():
        chosen = json.load(open(cfile))

    # 4-5: train + generate per size
    done_sizes = []
    for s in sizes:
        data = out / f"data_{s}"
        if not a.dry_run and not data.exists():
            print(f"\nskipping {s}: {data} was not built (see the 'skipping' line from the build above: "
                  f"the training pool probably has fewer words than that)")
            continue
        adapters = out / f"adapters_{s}"
        best_dir = out / f"best_{s}"
        log = out / f"log_{s}.txt"
        if (adapters / "TRAINED").exists():
            print(f"\n[{s}] training already finished; skipping")
        else:
            if adapters.exists() and any(adapters.iterdir()):
                raise SystemExit(f"{adapters} exists but did not finish. I won't delete it. "
                                 f"Rename or move it (e.g. mv {adapters} {adapters}_partial) and re-run.")
            n_train = count_lines(data / "train.jsonl") if not a.dry_run else 100
            iters = max(6, math.ceil(n_train * a.passes / 4))
            every = max(1, min(10, round(iters / 20)))
            print(f"\n[{s}] {n_train} training emails -> {iters} iterations, evaluating/saving every {every}")
            run(["mlx_lm.lora", "--model", MODEL, "--train", "--data", str(data), "--iters", str(iters),
                 "--batch-size", "4", "--steps-per-report", str(every), "--steps-per-eval", str(every),
                 "--save-every", str(every), "--mask-prompt", "--max-seq-length", "1024",
                 "--learning-rate", "2e-5", "--num-layers", "-1", "--grad-checkpoint",
                 "--adapter-path", str(adapters)], a, log=log, show=re.compile(r"\sval\s"))
            if not a.dry_run:
                (adapters / "TRAINED").write_text("ok")
        if not a.dry_run:
            if str(s) not in chosen:
                b = best_checkpoint(log, adapters)
                if b is None:
                    raise SystemExit(f"No usable validation lines in {log}")
                chosen[str(s)] = {"iter": b[0], "val_loss": b[1]}
                best_dir.mkdir(exist_ok=True)
                shutil.copy(adapters / "adapter_config.json", best_dir / "adapter_config.json")
                shutil.copy(adapters / f"{b[0]:07d}_adapters.safetensors", best_dir / "adapters.safetensors")
                json.dump(chosen, open(cfile, "w"), indent=1)
            print(f"[{s}] best checkpoint: iteration {chosen[str(s)]['iter']} (val {chosen[str(s)]['val_loss']})")
        gen = out / f"gen_{s}.jsonl"
        if not gen.exists():
            run(["python", "gen_pilot.py", "--adapter", str(best_dir), "--data", str(data),
                 "--n", str(a.test_n), "--out", str(gen)], a)
        done_sizes.append(s)

    # baseline (untouched model); the test set is identical across sizes, so one run is enough
    if done_sizes and not (out / "gen_base.jsonl").exists():
        run(["python", "gen_pilot.py", "--adapter", "none", "--data", str(out / f"data_{done_sizes[0]}"),
             "--n", str(a.test_n), "--out", str(out / "gen_base.jsonl")], a)

    print("\n=== Done: training and generation finished. ===")
    print("Next: follow the README from step 1 (judging is steps 6-9, run through Claude subagents in a chat session).")
    print("Do not run judge_study.py; it is not part of this study.")


if __name__ == "__main__":
    main()

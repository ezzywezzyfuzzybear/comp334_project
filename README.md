# Building and Detecting AI Impersonators: A Case Study
Ezra Matheson, Anthony Ganci, Ben McKinney, Roy Krueger
COMP334

A small language model is fine-tuned on one author's email (Jeff Dasovich, public Enron corpus) to impersonate him. Four judges (two local classifiers, two Claude judges) then try to tell his real
email from the fakes. A judge "detects" a fake set only if its accuracy differs from 50% at p < 0.05 (exact binomial, fixed before scoring).

| Phase | What happens | Steps |
| --- | --- | --- |
| 1. Create the impersonator | Fine-tune Llama 3.2 3B (LoRA) at four training sizes, keep the best checkpoint of each, write fakes | `run_study.py`, steps 4 and 5 |
| 2. Create the judges | Build the pools and training sets, train two local judges, set up two Claude judges | steps 1-3, 6, 7, 8 |
| 3. Score the judges | Every judge scores the same 100 real test emails against six fake sets | steps 9, 10 |

## Requirements and setup

- Apple-Silicon Mac with MLX for training and generation (Python 3.13, `mlx_lm`, `datasets`).
- `scikit-learn`, `scipy`, `numpy` for the local judges and scoring (the Dec 7 runs used scikit-learn 1.9.1).
- A Claude chat session linked to this folder (Claude Sonnet 5.5 subagents) for the gists and the Claude judges.
- Access to some third-party AI model.
- The Enron corpus is the public `dpdl-benchmark/enron-maildir` dataset, read through the Hugging Face `datasets` cache (step 2).

```
python -m venv .venv && source .venv/bin/activate
pip install mlx-lm datasets scikit-learn scipy numpy
```
Run every command from this folder (the one containing `impersonator/`) with the venv active. Scripts write only inside
`judges_and_results/data/`, `judges_and_results/results/` and `impersonator/`, and never delete anything. To start over, move `data/` and `results/` aside.

## The four studies

Every judge learns from 400 labeled emails (200 "Jeff", 200 "not Jeff") and is scored on the same 100 real test emails
against six fake sets: untuned Llama, our impersonator at 1k, 5k, 20k and 80k words, and GPT-6. No judge ever trains on
untuned or GPT-6 fakes; GPT-6 is a test set only, to check whether a judge that learned our fakes generalizes.

| Email Pool  | Contents | Used by |
| --- | --- | --- |
| P | The impersonator's 80k training emails (1,288) | Trains our impersonator; all 1,288 are also uploaded to GPT-6 as examples (test fakes only) |
| V | 40 validation emails | Chose our checkpoints; nothing else |
| T | 100 test emails | The real side of every test; their gists prompt the test fakes |
| H | Emails with no 12-word run shared with P, V, T or each other | 200 are the judges' "Jeff" examples; gists of 100 prompt our 100 training fakes |
| O | Other senders' emails, length-matched to H, max 5 per sender | The judges' "not Jeff" examples | 

| Study | Judge | "Jeff" examples | "Not Jeff" examples |
| --- | --- | --- | --- |
| 1 | Local classifier | 200 H emails | 200 O emails (other senders) |
| 2 | Local classifier | the same 200 H | 100 O + 100 fakes from our impersonator |
| 3 | Claude | the same 200 H | the same as study 1 |
| 4 | Claude | the same 200 H | the same as study 2 |

| Comparison | Pairs | What it answers |
| --- | --- | --- |
| Do our fakes help? | 1 vs 2 (local), 3 vs 4 (Claude) | On our fakes (1k-80k): claim 2. On GPT-6: claim 3, whether it holds against a different impersonator. On untuned fakes: a style no judge saw. |
| Local vs Claude | 1 vs 3, 2 vs 4 | Judge type, with identical training data. |

Every result is also reported without the 4 test emails (idx 1, 4, 48, 83) that have near-copies in P.

## Results at a glance (Dec 7; accuracy on 100 real vs about 100 fakes; 50% = guessing)

| Fake set | 1 Local | 2 Local + our fakes | 3 Claude | 4 Claude + our fakes |
| --- | --- | --- | --- | --- |
| Untuned Llama | 78.3% | 74.7% | 100.0% | 99.5% |
| Our 1k | 54.8% | 70.1% | 93.4% | 93.9% |
| Our 5k | 57.4% (borderline, p = 0.045) | 68.2% | 69.7% | 84.1% |
| Our 20k | 51.0% | 56.1% | 64.1% | 71.7% |
| Our 80k | 52.8% | 56.3% | 61.4% | 66.0% |
| GPT-6 | 42.0% (below chance) | 48.0% | 76.5% | 75.0% |

Full tables: `judges_and_results/results/summary.md` (with and without the 4 near-copy emails). Two things to know before re-running:

- **Claude judges read the examples in four files of 100.** A single read of the 400-example file is cut off after about 146 examples,
  so the first Claude runs saw only about a third of them. Both studies were re-run with `data/claude/study3|4/examples_part1.json` ... `part4.json`
  (`n` 1-100, 101-200, 201-300, 301-400), and each judge had to confirm it read all four.
- **The "Best, Jeff" sign-off is a strong cue for the local judges.** 61% of real test emails end with it, 170 of the 200 other-sender emails do not,
  and 100% of GPT-6 fakes do, which is why study 1 scores GPT-6 below chance. All headline results keep it. Sensitivity check, studies 1-2 re-run with it
  stripped (`results/signoff_stripped_studies_1_2.md`): GPT-6 goes to 49.5% (study 1) and 50.5% (study 2). Studies 3-4 were not re-run without it.

## Model tuning parameters

**Impersonator** (frozen before the study; the same for all four sizes; set in `run_study.py`, saved in each `adapter_config.json`)
| Parameter | Value |
| --- | --- |
| Base model | `mlx-community/Llama-3.2-3B-Instruct-4bit` |
| Method | LoRA (`mlx_lm.lora`), all layers (`--num-layers -1`) |
| LoRA rank / scale / dropout | 8 / 20 / 0.0 |
| Optimizer / learning rate | Adam / 2e-5, constant |
| Batch size | 4 |
| Max sequence length | 1,024 tokens |
| Training example | `Write an email that says: <gist>` followed by the real email; loss on the email only (`--mask-prompt`) |
| Gradient checkpointing | on |
| Passes planned | 3 over the data: iterations = max(6, ceil(emails x 3 / 4)) |
| Evaluate and save | every max(1, min(10, round(iterations / 20))) steps; 25 validation batches (40 validation emails, V) |
| Checkpoint kept | lowest validation loss |
| Seed | 0 |

| Size (words) | Training emails | Planned iterations | Save/eval every | Kept iteration | Validation loss |
| --- | --- | --- | --- | --- | --- |
| 1,000 | 16 | 12 | 1 | 6 | 2.661 |
| 5,000 | 80 | 60 | 3 | 18 | 2.544 |
| 20,000 | 301 | 226 | 10 | 80 | 2.437 |
| 80,000 | 1,288 | 966 | 10 | 330 | 2.341 |

**Generating impersonated emails**: prompt `Write an email that says: <gist>`, temperature 0.7, top-p 0.9,
max 500 tokens, seed 0, one email per prompt. Fakes under 10 words or with non-ASCII characters are redrawn (up to 3 attempts).

**Local judge** (studies 1-2, `07_local_judges.py`): TF-IDF with character 2-4-grams (`char_wb`, min_df 2, sublinear TF, case kept)
plus word 1-2-grams (min_df 2, sublinear TF), logistic regression (C = 3, max_iter 5000). Decision threshold from 5-fold
cross-validation on the 400 training emails, set to accept 90% of the real Jeff emails. No layout or style features.

**Claude judge** (studies 3-4): Claude Sonnet 5.5, a fresh subagent per batch. Each batch shows 400 labeled examples (four files of 100) and
40 candidates (20 real, 20 fake). Output per candidate: verdict ("author" or "not_author"), confidence 50-100, reason of at most 15 words.
30 batches per study, at most 20 subagents at once.

**Scoring** (`10_score.py`): accuracy against 50% with an exact two-sided binomial test (`ALPHA = 0.05`), Wilson 95% intervals,
AUC, exact McNemar tests between studies on the same candidates.

## Layout

```
run_study.py, prep_enron.py, gist_emails.py, gen_pilot.py, verify_v2_splits.py   Phase 1: build data, train, pick checkpoints
impersonator/        emails.jsonl, gists.jsonl, data_<size>/, log_<size>.txt, best_<size>/ (chosen adapters), chosen.json, gen_*.jsonl (impersonator fakes), gist prompts
judges_and_results/   01-10 scripts, fs_common.py (paths, filter, redaction, normalization, statistics), gen_one.py (one sample),
                 prompts/ (JUDGE_PROMPT_v3.md), data/ (all study data), results/ (all scores),
                 manual_third_party/ (the GPT-6 upload and outputs)
```

## Run it

**Every time you open a new terminal**, go to this folder and activate the virtual environment first (your prompt should then start with `(.venv)`):
```
cd path/to/submission
source .venv/bin/activate
```
If you reuse the project's venv one folder up, use `source ../.venv/bin/activate` instead. Check with `which python`; it should point inside a `.venv` folder.

**Quick check.** All study data and scores are included. The first command re-trains and re-scores the two local judges (studies 1-2); the second rebuilds `results/summary.md` from all four studies, using the saved Claude verdicts for studies 3-4.
```
python judges_and_results/07_local_judges.py
python judges_and_results/10_score.py
```

**Order for a full re-run:** `run_study.py`, then steps 1-3, then 4 and 5 (they need the gists from step 3), then 6, 7, 8, 9, 10. The sections below group the steps by phase, so steps 4 and 5 appear before steps 1-3.

### Phase 1: the impersonator

**What this phase produces.** Four fine-tuned Llama 3.2 3B adapters (one per training size: 1k, 5k, 20k, 80k words of Jeff Dasovich's sent mail), plus their fake emails for the 100 test emails. You do not have to redo it: everything it produces is already in `impersonator/` (`data_<size>/`, `best_<size>/`, `chosen.json`, `gen_*.jsonl`, training logs). To proceed, you may either:

**Skip it:** Use the included `impersonator/best_<size>/` adapters and go straight to the later steps.

OR

**Retrain everything (Mac with Apple silicon, MLX; the 80k run is the long one, 966 iterations, so allow hours):** From the `submission/` folder, with the venv active:
```
python run_study.py --owner dasovich-j --sender "Jeff Dasovich" --sig-name "Best," --out ./impersonator --sizes 1000,5000,20000,80000 --dry-run
python run_study.py --owner dasovich-j --sender "Jeff Dasovich" --sig-name "Best," --out ./impersonator --sizes 1000,5000,20000,80000
```
1. Run the first command. `--dry-run` prints every command and runs nothing; check it looks right.
2. Move the finished folders aside, because training will not start over existing results. For each size: `mv impersonator/best_<size> impersonator/best_<size>_old`, and delete or move `impersonator/chosen.json` and `impersonator/gen_*.jsonl` (the script skips any size already in `chosen.json` and any `gen_` file that exists).
3. Run the second command. For each size it (a) rebuilds `data_<size>/` with the same seed, (b) trains with `mlx_lm.lora` using the parameters in the tuning table above, (c) reads the training log and copies the checkpoint with the lowest validation loss into `best_<size>/`, recording it in `chosen.json`, and (d) calls `gen_pilot.py` to write `gen_<size>.jsonl` (the impersonator's fakes for the 100 test emails), then once for the untuned base model (`gen_base.jsonl`). `emails.jsonl` and `gists.jsonl` are already present, so the email filtering and gisting steps are skipped (gisting would call an LLM).
4. Expected result: `chosen.json` with, per size, the kept iteration and validation loss (1k: 6 / 2.661, 5k: 18 / 2.544, 20k: 80 / 2.437, 80k: 330 / 2.341). Small differences are normal; training is not bit-for-bit reproducible across machines.
5. If training is interrupted, `run_study.py` will not overwrite the half-finished folder. Run `mv impersonator/adapters_<size> impersonator/adapters_<size>_partial` and run the second command again.

**Step 4. Our impersonator writes 100 judge-training fakes** (Mac, MLX)
```
python judges_and_results/04_gen_ours.py
```
25 fakes from each of the 1k, 5k, 20k and 80k models, using the chosen checkpoints in `impersonator/best_<size>/`. If it stops, run it again; finished
fakes are kept. One sample for any gist: `python judges_and_results/gen_one.py "<gist>" --sizes 80000`.

**Step 5. A third-party impersonator (GPT-6) writes 100 test fakes** (test set only; no judge trains on these)
We did it by hand through the ChatGPT website because a free API key could not carry the full prompt. The study uses one generator only, and step 6 stops if the file mixes generators.
```
python judges_and_results/05a_prepare_manual.py                  # writes manual_third_party/: the upload file and ten paste_NN.txt messages
# In ChatGPT: attach P_emails_upload.txt with paste_00_setup.txt; then send paste_01.txt ... paste_10.txt, one message each;
# save each reply as out_01.txt ... out_10.txt in the same folder.
python judges_and_results/05b_import_manual.py --check           # reports what the out files hold; writes nothing
python judges_and_results/05b_import_manual.py --model "ChatGPT (GPT-6), <date>"
```
The import treats each line of ChatGPT's reply as a paragraph and keeps a "Best," + name sign-off together (raw text in `raw_fake`). The P emails and gists are sent to OpenAI through the ChatGPT app; all are public Enron email. Refusals are flagged but not dropped.

### Phase 2: the judges

**Step 1. Build the pools**
```
python judges_and_results/01_build_sets.py
```
Check the printout: 1,180 H candidates and 4 flagged test emails (idx 1, 4, 48, 83) when dry-run on Dec 7. The flagged ones have a near-copy (shared
12-word run) in P; every result is later shown with and without them.

**Step 2. Pick the other senders' emails** (minutes; reads the Enron corpus from the `datasets` cache)
```
python judges_and_results/02_build_others.py
```
Check: 200 emails from many senders, median length close to H's.

**Step 3a. Claude writes the 100 H gists** (in a Claude chat linked to this folder). Say: "Run step 3a of README.md." Instructions for Claude are
at the end of this file. Outputs appear in `data/h_gist_out/`.

**Step 3b. Check the gists**
```
python judges_and_results/03_assemble_gists.py
```
If it reports missing or invalid gists it writes a retry batch; ask Claude to run that batch too, then run 3b again. Done when it writes `data/h_gists.jsonl`.

**Step 6. Build the test set and the two training sets** (seconds)
```
python judges_and_results/06_assemble_sets.py
```
Read `results/sets_report.json` before going on: every fake set's refusals and filter rejections; the 8-word copy check against P (compare each fake set
with `real_test`, the real emails' baseline); median lengths (a large gap between a fake set and the real emails is a tell; report it); `approx_tokens` per
training set (what each Claude batch must read). It stops if a training set does not have exactly 100 usable fakes.

**Decide before scoring.** The bar is set at the top of `10_score.py` (`ALPHA = 0.05`) and was fixed on Dec 7 before any score existed: a judge detects a fake
set only if its accuracy is significantly different from 50% (exact two-sided binomial, p < 0.05; with 200 trials, 115 or more correct detects, 85 or fewer is
below chance). Do not change it after seeing results.

**Step 7. Studies 1-2: local judges** (a minute or two)
```
python judges_and_results/07_local_judges.py
```

**Step 8. Build the Claude batches for studies 3-4** (seconds)
```
python judges_and_results/08_claude_batches.py
```
30 batches per study (6 fake sets x 5 batches of 20 real + 20 fake), 60 in total. Every batch re-reads the 400 examples, so this is about a quarter of the cost
of 10-candidate batches. `--per-side 5` restores those.

### Phase 3: scoring

**Step 9a. Claude judges studies 3-4** (in a Claude chat linked to this folder). Say: "Run step 9a of README.md for study 3" (then 4). Each batch reads the
study's 400 examples as four files of 100 (`examples_part1.json` ... `part4.json`; split them from `examples.json` first if missing) plus its 40 candidates.
Reading the single 400-example file does not work. Expect a few million tokens per study (an estimate); at most 20 subagents run at once, so a study runs in two
waves, and a usage limit can interrupt it.

**Step 9b. Check and collect each study's verdicts**
```
python judges_and_results/09_assemble_claude.py --study 3        # then --study 4
```
If anything is missing it writes retry batches into `data/claude/study<N>/retry/`; have Claude run those, then repeat 9b.

**Step 10. Score everything**
```
python judges_and_results/10_score.py
```
Writes `results/summary.md` (tables) and `results/summary.json`. It can run at any point and scores whichever studies exist.

## Instructions for Claude (steps 3a and 9a)

Use the Agent tool; one fresh subagent per batch file (Claude Sonnet 5.5, as in the earlier runs); run them in parallel waves. A subagent receives only its
prompt file, its input paths and its output path, nothing else from the chat.

**Step 3a (gists):** prompt = the full text of `impersonator/GIST_PROMPT.md`, followed by "Batch file: <path>. Output path: <path>."
Batch files: `judges_and_results/data/h_gist_batches/batch_<NN>.json`; output: `judges_and_results/data/h_gist_out/out_<NN>.jsonl`.
Retry batches from 3b: `data/h_gist_batches_retry/batch_r00.json` -> `data/h_gist_out/out_r00.jsonl`.

**Step 9a (judging, study N):** prompt = the judging instructions (`judges_and_results/prompts/JUDGE_PROMPT_v3.md`), followed by
"EXAMPLES files: judges_and_results/data/claude/studyN/examples_part1.json ... examples_part4.json (read all four in full). BATCH file: <path>.
Output path: <path>." Each judge must reply with the last example `n` it read in each part (100,200,300,400); a judge that did not reach the end is re-run.
`JUDGE_PROMPT_v3.md` says "an EXAMPLES file" and has not been edited; the Dec 7 re-run used its content, lightly reworded, with the four-file reading
instruction added.
Batch files: `data/claude/studyN/batch_<cond>_<NN>.json`; output: `data/claude/studyN/out/out_<cond>_<NN>.jsonl`.
Retry batches: `data/claude/studyN/retry/batch_r<NN>.json` -> `data/claude/studyN/out/out_r<NN>.jsonl`.
Never open or pass `_key_do_not_show_judges.json` to a subagent. Do not edit any output by hand; rerun the batch.

## What will and will not reproduce exactly
- Local judges and scoring: the same verdicts, tables and conclusions. Raw scores can differ in the 16th decimal place between machines or library versions, so the
  score files may not be byte-identical, but every verdict and every number in `summary.md` matched on a re-run.
- Impersonator training and generation: seeded, but depends on the MLX and model versions; expect the same settings, not necessarily byte-identical fakes.
- Claude judge verdicts: not exactly. A re-judge of the same 100 real emails flipped 4 verdicts. Expect numbers within a few points.
- GPT-6 fakes: written by hand in ChatGPT, so they cannot be regenerated. The saved outputs are in `judges_and_results/manual_third_party/` and `data/thirdparty_test.jsonl`.

## Notes
- - `results/summary.md`, `sets_report.json`, `local_judges.json` and `data/pools.json` hold counts and scores only. The rest of `data/` (emails, fakes) and all adapters can
  impersonate a real, named person: please keep them on your own machine. All email text is public Enron mail.

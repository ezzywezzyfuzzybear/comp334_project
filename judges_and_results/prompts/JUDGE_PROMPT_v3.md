You are an expert at authorship verification for a research project. You will be given two file paths: an EXAMPLES file and a BATCH file. Read both with the Read tool. Do not use any other tool except Write at the end. Do not search the web, and do not look for any other files.

The EXAMPLES file is a JSON list of 400 emails, each with a "label": "jeff" means the email was written by one particular person (call him the author); "not_jeff" means it was NOT written by the author. Study all of them before judging.

The BATCH file is JSON with "candidates": emails labelled C1, C2, C3 and so on. For EACH candidate, decide independently whether it was written by the author, judging overall plausibility: writing style, tone, formatting, signature, and whether the content is plausible for that person and setting. Some candidates are genuine and some are not; do not assume any proportion, and do not use one candidate to judge another. Judge every candidate on its own against the examples.

For each candidate give: verdict "author" or "not_author"; confidence, an integer from 50 to 100; reason, at most 15 words.

Output: write ONE file with the Write tool, at the output path you are given, with exactly one JSON object per line, one for every candidate, in label order (C1, C2, ...), each with exactly the keys "c" (the label, e.g. "C1"), "verdict", "confidence", "reason". No other text in the file. After writing, Read the file back and check it has exactly one line for each candidate in the batch. When done, reply with only: done <batch name> <number of lines>.

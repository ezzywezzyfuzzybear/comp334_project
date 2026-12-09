"""Step 10. Score all four studies on the fixed test set and compare them.

  python judges_and_results/10_score.py              # uses whichever results/scores_study<N>.jsonl exist

For every study and fake set: real emails accepted, fakes caught, accuracy with a Wilson 95% interval, one-sided
binomial p against 50%, and AUC. "Caught at 90%" = share of fakes caught when the threshold is set so 90% of the
100 real test emails are accepted; it uses the test reals to place the threshold, so it is labelled an oracle
operating point, shown for information only. THE BAR (fixed Dec 7 before any score existed): a judge detects a fake set only if its
accuracy is significantly above 50% (exact two-sided binomial, p < 0.05); significantly below 50% means fooled in reverse; otherwise
indistinguishable from guessing. Paired exact McNemar tests compare studies on the same candidates.
Every number is also given without the test emails that have a near-copy in P (and without their fakes).
Writes results/summary.json and results/summary.md
"""
import json

import numpy as np
from sklearn.metrics import roc_auc_score

from fs_common import RESULTS, CONDITIONS, read_jsonl, write_json, wilson, binom_p_greater, mcnemar_exact

NAMES = {1: "Local, real only", 2: "Local, + our fakes", 3: "Claude, real only", 4: "Claude, + our fakes"}
# within a judge: do our fakes help? same training data, different judge: local vs Claude
PAIRS = [(1, 2), (3, 4), (1, 3), (2, 4)]
ALPHA = 0.05   # THE BAR, fixed Dec 7 before any score existed: a judge DETECTS a fake set only if its accuracy is significantly above 50% (exact
# two-sided binomial test, p < 0.05, against pure guessing). Significantly below 50% = fooled in reverse. Otherwise = indistinguishable from guessing.
# With 100 real + 100 fakes that means 115 or more correct of 200 (57.5%) to detect, 85 or fewer (42.5%) to be below chance.
S = {n: read_jsonl(RESULTS / f"scores_study{n}.jsonl") for n in NAMES if (RESULTS / f"scores_study{n}.jsonl").exists()}
if not S:
    raise SystemExit("no results/scores_study<N>.jsonl yet: run step 7 and/or step 9 first")


def metrics(rows, cond, drop_tainted):
    rows = [r for r in rows if not (drop_tainted and r["tainted"])]
    real = [r for r in rows if r["kind"] == "real" and r.get("pass", cond) == cond]   # Claude judges reals once per pass
    fake = [r for r in rows if r["cond"] == cond]
    ra = sum(r["verdict"] == "author" for r in real)
    fc = sum(r["verdict"] == "not_author" for r in fake)
    n, k = len(real) + len(fake), ra + fc
    lo, hi = wilson(k, n)
    rs, fs = np.array([r["score"] for r in real]), np.array([r["score"] for r in fake])
    thr90 = float(np.quantile(rs, 0.10))
    return dict(real=len(real), fakes=len(fake), real_accepted=ra / len(real), fakes_caught=fc / len(fake),
                accuracy=k / n, ci=[lo, hi], p_vs_chance=binom_p_greater(k, n),
                auc=float(roc_auc_score([1] * len(real) + [0] * len(fake), list(rs) + list(fs))),
                caught_at_90_oracle=float((fs < thr90).mean()), p_two=min(1.0, 2 * min(binom_p_greater(k, n), binom_p_greater(n - k, n))),
                verdict=("detects" if k / n > 0.5 else "below chance") if min(1.0, 2 * min(binom_p_greater(k, n), binom_p_greater(n - k, n))) < ALPHA else "indistinguishable")


def correct(rows, cond, drop_tainted):
    return {r["cid"]: (r["verdict"] == "author") == (r["kind"] == "real") for r in rows
            if ((r["kind"] == "real" and r.get("pass", cond) == cond) or r["cond"] == cond) and not (drop_tainted and r["tainted"])}


out = {"bar": "accuracy significantly different from 50% (exact two-sided binomial, alpha 0.05)", "alpha": ALPHA, "studies": {}, "pairs": {}}
md = ["# Focused study results", "", f"Bar: a judge detects a fake set if its accuracy is significantly above 50% (exact two-sided binomial test, p < {ALPHA}); it is fooled in reverse if significantly below; otherwise indistinguishable from guessing. With 100 real + 100 fakes, 115 or more correct of 200 (57.5%) is needed to detect and 85 or fewer (42.5%) to be below chance. Fake sets with fewer judged fakes need a similar share. Caught at 90% is shown for information only.", ""]
for drop in (False, True):
    tag = "without_tainted" if drop else "all"
    md += [f"## {'Without the test emails that have a near-copy in P' if drop else 'All test emails'}", "",
           "| Study | Fake set | Accuracy (95% CI) | Two-sided p vs 50% | Verdict | Real accepted | Fakes caught | Caught at 90% (oracle) | AUC |",
           "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for n, rows in S.items():
        for c in CONDITIONS:
            if not any(r["cond"] == c for r in rows):
                continue
            m = metrics(rows, c, drop)
            out["studies"].setdefault(tag, {}).setdefault(str(n), {})[c] = m
            md.append(f"| {n}. {NAMES[n]} | {c} | {m['accuracy']:.1%} ({m['ci'][0]:.1%}–{m['ci'][1]:.1%}) | {m['p_two']:.3g} | {m['verdict']} | "
                      f"{m['real_accepted']:.0%} | {m['fakes_caught']:.0%} | {m['caught_at_90_oracle']:.0%} | {m['auc']:.3f} |")
    md += ["", "| Pair | Fake set | Accuracy A | Accuracy B | Only A right | Only B right | McNemar p |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for x, y in PAIRS:
        if x not in S or y not in S:
            continue
        for c in CONDITIONS:
            ca, cb = correct(S[x], c, drop), correct(S[y], c, drop)
            common = sorted(set(ca) & set(cb))
            if not common:
                continue
            b = sum(ca[k] and not cb[k] for k in common)
            d = sum(cb[k] and not ca[k] for k in common)
            p = mcnemar_exact(b, d)
            out["pairs"].setdefault(tag, {})[f"{x}v{y}|{c}"] = dict(n=len(common), only_a=b, only_b=d, p=p,
                                                                    acc_a=sum(ca[k] for k in common) / len(common),
                                                                    acc_b=sum(cb[k] for k in common) / len(common))
            md.append(f"| {x} vs {y} | {c} | {sum(ca[k] for k in common) / len(common):.1%} | {sum(cb[k] for k in common) / len(common):.1%} | {b} | {d} | {p:.3g} |")
    md.append("")
write_json(RESULTS / "summary.json", out)
(RESULTS / "summary.md").write_text("\n".join(md), encoding="utf-8")
print("\n".join(md))
print("\nwrote results/summary.json and results/summary.md")

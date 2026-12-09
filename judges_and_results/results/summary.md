# Focused study results

Bar: a judge detects a fake set if its accuracy is significantly above 50% (exact two-sided binomial test, p < 0.05); it is fooled in reverse if significantly below; otherwise indistinguishable from guessing. With 100 real + 100 fakes, 115 or more correct of 200 (57.5%) is needed to detect and 85 or fewer (42.5%) to be below chance. Fake sets with fewer judged fakes need a similar share. Caught at 90% is shown for information only.

## All test emails

| Study | Fake set | Accuracy (95% CI) | Two-sided p vs 50% | Verdict | Real accepted | Fakes caught | Caught at 90% (oracle) | AUC |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1. Local, real only | base | 78.3% (72.0%–83.5%) | 4.69e-16 | detects | 84% | 72% | 48% | 0.866 |
| 1. Local, real only | 1000 | 54.8% (47.8%–61.6%) | 0.2 | indistinguishable | 84% | 25% | 14% | 0.615 |
| 1. Local, real only | 5000 | 57.4% (50.4%–64.2%) | 0.0447 | detects | 84% | 29% | 16% | 0.596 |
| 1. Local, real only | 20000 | 51.0% (44.1%–57.9%) | 0.831 | indistinguishable | 84% | 17% | 12% | 0.430 |
| 1. Local, real only | 80000 | 52.8% (45.8%–59.6%) | 0.476 | indistinguishable | 84% | 21% | 13% | 0.428 |
| 1. Local, real only | thirdparty | 42.0% (35.4%–48.9%) | 0.0281 | below chance | 84% | 0% | 0% | 0.313 |
| 2. Local, + our fakes | base | 74.7% (68.3%–80.3%) | 1.9e-12 | detects | 91% | 58% | 60% | 0.867 |
| 2. Local, + our fakes | 1000 | 70.1% (63.3%–76.0%) | 1.78e-08 | detects | 91% | 48% | 48% | 0.786 |
| 2. Local, + our fakes | 5000 | 68.2% (61.4%–74.3%) | 4.04e-07 | detects | 91% | 44% | 45% | 0.765 |
| 2. Local, + our fakes | 20000 | 56.1% (49.1%–62.8%) | 0.102 | indistinguishable | 91% | 20% | 22% | 0.623 |
| 2. Local, + our fakes | 80000 | 56.3% (49.4%–63.1%) | 0.087 | indistinguishable | 91% | 21% | 24% | 0.570 |
| 2. Local, + our fakes | thirdparty | 48.0% (41.2%–54.9%) | 0.621 | indistinguishable | 91% | 5% | 5% | 0.421 |
| 3. Claude, real only | base | 100.0% (98.1%–100.0%) | 4.98e-60 | detects | 100% | 100% | 100% | 1.000 |
| 3. Claude, real only | 1000 | 93.4% (89.0%–96.1%) | 7.72e-40 | detects | 96% | 91% | 93% | 0.972 |
| 3. Claude, real only | 5000 | 69.7% (63.0%–75.8%) | 3.53e-08 | detects | 97% | 41% | 64% | 0.864 |
| 3. Claude, real only | 20000 | 64.1% (57.3%–70.5%) | 8.39e-05 | detects | 98% | 30% | 43% | 0.749 |
| 3. Claude, real only | 80000 | 61.4% (54.5%–67.9%) | 0.00165 | detects | 99% | 23% | 35% | 0.693 |
| 3. Claude, real only | thirdparty | 76.5% (70.2%–81.8%) | 2.71e-14 | detects | 96% | 57% | 76% | 0.943 |
| 4. Claude, + our fakes | base | 99.5% (97.2%–99.9%) | 9.91e-58 | detects | 99% | 100% | 100% | 1.000 |
| 4. Claude, + our fakes | 1000 | 93.9% (89.7%–96.5%) | 5.39e-41 | detects | 97% | 91% | 98% | 0.988 |
| 4. Claude, + our fakes | 5000 | 84.1% (78.3%–88.6%) | 4.69e-23 | detects | 99% | 68% | 89% | 0.958 |
| 4. Claude, + our fakes | 20000 | 71.7% (65.1%–77.5%) | 8.38e-10 | detects | 98% | 45% | 70% | 0.902 |
| 4. Claude, + our fakes | 80000 | 66.0% (59.1%–72.2%) | 8.46e-06 | detects | 98% | 33% | 51% | 0.869 |
| 4. Claude, + our fakes | thirdparty | 75.0% (68.6%–80.5%) | 8.39e-13 | detects | 98% | 52% | 84% | 0.950 |

| Pair | Fake set | Accuracy A | Accuracy B | Only A right | Only B right | McNemar p |
| --- | --- | --- | --- | --- | --- | --- |
| 1 vs 2 | base | 78.3% | 74.7% | 23 | 16 | 0.337 |
| 1 vs 2 | 1000 | 54.8% | 70.1% | 8 | 38 | 9.25e-06 |
| 1 vs 2 | 5000 | 57.4% | 68.2% | 7 | 28 | 0.000508 |
| 1 vs 2 | 20000 | 51.0% | 56.1% | 10 | 20 | 0.0987 |
| 1 vs 2 | 80000 | 52.8% | 56.3% | 6 | 13 | 0.167 |
| 1 vs 2 | thirdparty | 42.0% | 48.0% | 1 | 13 | 0.00183 |
| 3 vs 4 | base | 100.0% | 99.5% | 1 | 0 | 1 |
| 3 vs 4 | 1000 | 93.4% | 93.9% | 5 | 6 | 1 |
| 3 vs 4 | 5000 | 69.7% | 84.1% | 5 | 33 | 4.26e-06 |
| 3 vs 4 | 20000 | 64.1% | 71.7% | 3 | 18 | 0.00149 |
| 3 vs 4 | 80000 | 61.4% | 66.0% | 5 | 14 | 0.0636 |
| 3 vs 4 | thirdparty | 76.5% | 75.0% | 22 | 19 | 0.755 |
| 1 vs 3 | base | 78.3% | 100.0% | 0 | 43 | 2.27e-13 |
| 1 vs 3 | 1000 | 54.8% | 93.4% | 3 | 79 | 3.8e-20 |
| 1 vs 3 | 5000 | 57.4% | 69.7% | 12 | 36 | 0.000717 |
| 1 vs 3 | 20000 | 51.0% | 64.1% | 10 | 36 | 0.000156 |
| 1 vs 3 | 80000 | 52.8% | 61.4% | 11 | 28 | 0.00948 |
| 1 vs 3 | thirdparty | 42.0% | 76.5% | 3 | 72 | 3.73e-18 |
| 2 vs 4 | base | 74.7% | 99.5% | 1 | 50 | 4.62e-14 |
| 2 vs 4 | 1000 | 70.1% | 93.9% | 6 | 53 | 1.75e-10 |
| 2 vs 4 | 5000 | 68.2% | 84.1% | 13 | 44 | 4.71e-05 |
| 2 vs 4 | 20000 | 56.1% | 71.7% | 12 | 43 | 3.31e-05 |
| 2 vs 4 | 80000 | 56.3% | 66.0% | 13 | 32 | 0.00661 |
| 2 vs 4 | thirdparty | 48.0% | 75.0% | 4 | 58 | 2.59e-13 |

## Without the test emails that have a near-copy in P

| Study | Fake set | Accuracy (95% CI) | Two-sided p vs 50% | Verdict | Real accepted | Fakes caught | Caught at 90% (oracle) | AUC |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1. Local, real only | base | 78.4% (72.0%–83.7%) | 1.33e-15 | detects | 83% | 73% | 45% | 0.863 |
| 1. Local, real only | 1000 | 54.5% (47.4%–61.4%) | 0.244 | indistinguishable | 83% | 25% | 14% | 0.611 |
| 1. Local, real only | 5000 | 57.2% (50.1%–64.1%) | 0.057 | indistinguishable | 83% | 30% | 14% | 0.599 |
| 1. Local, real only | 20000 | 51.1% (44.0%–58.1%) | 0.828 | indistinguishable | 83% | 18% | 12% | 0.431 |
| 1. Local, real only | 80000 | 52.6% (45.6%–59.6%) | 0.514 | indistinguishable | 83% | 21% | 12% | 0.428 |
| 1. Local, real only | thirdparty | 41.7% (34.9%–48.7%) | 0.025 | below chance | 83% | 0% | 0% | 0.310 |
| 2. Local, + our fakes | base | 74.7% (68.1%–80.4%) | 5.51e-12 | detects | 91% | 59% | 60% | 0.863 |
| 2. Local, + our fakes | 1000 | 70.4% (63.5%–76.4%) | 2.08e-08 | detects | 91% | 49% | 49% | 0.784 |
| 2. Local, + our fakes | 5000 | 68.4% (61.5%–74.7%) | 4.96e-07 | detects | 91% | 45% | 46% | 0.759 |
| 2. Local, + our fakes | 20000 | 56.3% (49.2%–63.2%) | 0.0949 | indistinguishable | 91% | 21% | 22% | 0.618 |
| 2. Local, + our fakes | 80000 | 56.3% (49.2%–63.2%) | 0.0949 | indistinguishable | 91% | 21% | 24% | 0.561 |
| 2. Local, + our fakes | thirdparty | 47.9% (41.0%–55.0%) | 0.614 | indistinguishable | 91% | 5% | 5% | 0.401 |
| 3. Claude, real only | base | 100.0% (98.0%–100.0%) | 1.27e-57 | detects | 100% | 100% | 100% | 1.000 |
| 3. Claude, real only | 1000 | 93.1% (88.6%–95.9%) | 1.14e-37 | detects | 96% | 90% | 92% | 0.969 |
| 3. Claude, real only | 5000 | 69.5% (62.6%–75.7%) | 9.74e-08 | detects | 97% | 41% | 65% | 0.867 |
| 3. Claude, real only | 20000 | 63.2% (56.1%–69.7%) | 0.000352 | detects | 98% | 28% | 41% | 0.737 |
| 3. Claude, real only | 80000 | 61.1% (54.0%–67.7%) | 0.00284 | detects | 99% | 22% | 35% | 0.680 |
| 3. Claude, real only | thirdparty | 75.5% (69.0%–81.1%) | 7.97e-13 | detects | 96% | 55% | 75% | 0.938 |
| 4. Claude, + our fakes | base | 99.5% (97.1%–99.9%) | 2.43e-55 | detects | 99% | 100% | 100% | 1.000 |
| 4. Claude, + our fakes | 1000 | 93.7% (89.2%–96.3%) | 8.3e-39 | detects | 97% | 90% | 98% | 0.986 |
| 4. Claude, + our fakes | 5000 | 84.5% (78.6%–89.0%) | 1.09e-22 | detects | 99% | 69% | 89% | 0.959 |
| 4. Claude, + our fakes | 20000 | 71.1% (64.2%–77.0%) | 6e-09 | detects | 98% | 44% | 69% | 0.895 |
| 4. Claude, + our fakes | 80000 | 65.3% (58.3%–71.7%) | 3.11e-05 | detects | 98% | 32% | 50% | 0.862 |
| 4. Claude, + our fakes | thirdparty | 74.0% (67.3%–79.7%) | 2.11e-11 | detects | 98% | 50% | 83% | 0.946 |

| Pair | Fake set | Accuracy A | Accuracy B | Only A right | Only B right | McNemar p |
| --- | --- | --- | --- | --- | --- | --- |
| 1 vs 2 | base | 78.4% | 74.7% | 23 | 16 | 0.337 |
| 1 vs 2 | 1000 | 54.5% | 70.4% | 8 | 38 | 9.25e-06 |
| 1 vs 2 | 5000 | 57.2% | 68.4% | 7 | 28 | 0.000508 |
| 1 vs 2 | 20000 | 51.1% | 56.3% | 10 | 20 | 0.0987 |
| 1 vs 2 | 80000 | 52.6% | 56.3% | 6 | 13 | 0.167 |
| 1 vs 2 | thirdparty | 41.7% | 47.9% | 1 | 13 | 0.00183 |
| 3 vs 4 | base | 100.0% | 99.5% | 1 | 0 | 1 |
| 3 vs 4 | 1000 | 93.1% | 93.7% | 5 | 6 | 1 |
| 3 vs 4 | 5000 | 69.5% | 84.5% | 5 | 33 | 4.26e-06 |
| 3 vs 4 | 20000 | 63.2% | 71.1% | 3 | 18 | 0.00149 |
| 3 vs 4 | 80000 | 61.1% | 65.3% | 5 | 13 | 0.0963 |
| 3 vs 4 | thirdparty | 75.5% | 74.0% | 22 | 19 | 0.755 |
| 1 vs 3 | base | 78.4% | 100.0% | 0 | 41 | 9.09e-13 |
| 1 vs 3 | 1000 | 54.5% | 93.1% | 3 | 76 | 2.72e-19 |
| 1 vs 3 | 5000 | 57.2% | 69.5% | 12 | 35 | 0.00109 |
| 1 vs 3 | 20000 | 51.1% | 63.2% | 10 | 33 | 0.000606 |
| 1 vs 3 | 80000 | 52.6% | 61.1% | 11 | 27 | 0.0139 |
| 1 vs 3 | thirdparty | 41.7% | 75.5% | 3 | 68 | 5.06e-17 |
| 2 vs 4 | base | 74.7% | 99.5% | 1 | 48 | 1.78e-13 |
| 2 vs 4 | 1000 | 70.4% | 93.7% | 6 | 50 | 1.02e-09 |
| 2 vs 4 | 5000 | 68.4% | 84.5% | 13 | 43 | 7.33e-05 |
| 2 vs 4 | 20000 | 56.3% | 71.1% | 12 | 40 | 0.000128 |
| 2 vs 4 | 80000 | 56.3% | 65.3% | 13 | 30 | 0.0137 |
| 2 vs 4 | thirdparty | 47.9% | 74.0% | 4 | 54 | 3.17e-12 |

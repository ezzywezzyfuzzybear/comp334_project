# Studies 1-2 re-run with the Jeff sign-off stripped from all training and test text

| Study | Fake set | Accuracy | p vs 50% | Verdict | Real accepted | Fakes caught | AUC |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | base | 67.7% | 7.29e-07 | detects | 89% | 46% | 0.779 |
| 1 | 1000 | 55.3% | 0.154 | indistinguishable | 89% | 21% | 0.614 |
| 1 | 5000 | 55.4% | 0.152 | indistinguishable | 89% | 20% | 0.539 |
| 1 | 20000 | 51.5% | 0.722 | indistinguishable | 89% | 13% | 0.504 |
| 1 | 80000 | 50.3% | 1 | indistinguishable | 89% | 10% | 0.474 |
| 1 | thirdparty | 49.5% | 0.944 | indistinguishable | 89% | 10% | 0.444 |
| 2 | base | 66.2% | 6.35e-06 | detects | 93% | 39% | 0.804 |
| 2 | 1000 | 66.0% | 8.46e-06 | detects | 93% | 38% | 0.792 |
| 2 | 5000 | 61.5% | 0.00156 | detects | 93% | 28% | 0.743 |
| 2 | 20000 | 56.1% | 0.102 | indistinguishable | 93% | 18% | 0.664 |
| 2 | 80000 | 56.3% | 0.087 | indistinguishable | 93% | 19% | 0.595 |
| 2 | thirdparty | 50.5% | 0.944 | indistinguishable | 93% | 8% | 0.496 |

Paired exact McNemar, study 2 vs study 1 (same test emails):

| Fake set | Study 1 | Study 2 | Only 1 right | Only 2 right | p |
| --- | --- | --- | --- | --- | --- |
| base | 67.7% | 66.2% | 19 | 16 | 0.736 |
| 1000 | 55.3% | 66.0% | 8 | 29 | 0.000753 |
| 5000 | 55.4% | 61.5% | 9 | 21 | 0.0428 |
| 20000 | 51.5% | 56.1% | 10 | 19 | 0.136 |
| 80000 | 50.3% | 56.3% | 3 | 15 | 0.00754 |
| thirdparty | 49.5% | 50.5% | 8 | 10 | 0.815 |

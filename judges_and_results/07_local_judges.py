"""Step 7. Studies 1-2: train the local judge on each training set and score the fixed test set.

  python judges_and_results/07_local_judges.py

Frozen recipe (no layout or style features, so formatting cannot drive it): character 2-4-gram (word-bounded) and
word 1-2-gram TF-IDF, logistic regression (C=3). Threshold: 5-fold cross-validation on the 400 training emails only,
set so the judge accepts 90% of the 200 "jeff" emails. The test set is never used to fit or tune anything.
Writes results/scores_study1.jsonl and _study2 (one row per test candidate) and results/local_judges.json
"""
import json

import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold

from fs_common import DATA, RESULTS, SEED, read_jsonl, write_jsonl, write_json, need

ACCEPT = 0.90
STUDIES = {1: "realonly", 2: "ours"}


class Judge:
    def __init__(self):
        self.c = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), min_df=2, sublinear_tf=True, lowercase=False)
        self.w = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
        self.lr = LogisticRegression(C=3, max_iter=5000)

    def _x(self, texts, fit=False):
        f = (lambda v: v.fit_transform(texts)) if fit else (lambda v: v.transform(texts))
        return hstack([f(self.c), f(self.w)]).tocsr()

    def fit(self, texts, y):
        self.lr.fit(self._x(texts, True), y)
        return self

    def p_jeff(self, texts):
        return self.lr.predict_proba(self._x(texts))[:, 1]


need(DATA / "test_candidates.jsonl", "run step 6 first")
cands = read_jsonl(DATA / "test_candidates.jsonl")
summary = {}
for study, name in STUDIES.items():
    rows = read_jsonl(DATA / f"train_{name}.jsonl")
    texts = [r["text"] for r in rows]
    y = np.array([1 if r["label"] == "jeff" else 0 for r in rows])
    oof = np.zeros(len(y))
    for tr, te in StratifiedKFold(5, shuffle=True, random_state=SEED).split(texts, y):
        j = Judge().fit([texts[i] for i in tr], y[tr])
        oof[te] = j.p_jeff([texts[i] for i in te])
    thr = float(np.quantile(oof[y == 1], 1 - ACCEPT))
    judge = Judge().fit(texts, y)
    s = judge.p_jeff([c["text"] for c in cands])
    out = [dict(study=study, cid=c["cid"], kind=c["kind"], cond=c["cond"], idx=c["idx"], tainted=c["tainted"],
                score=float(v), verdict="author" if v >= thr else "not_author") for c, v in zip(cands, s)]
    write_jsonl(RESULTS / f"scores_study{study}.jsonl", out)
    summary[study] = dict(training_set=name, threshold=thr, cv_auc_on_training=float(roc_auc_score(y, oof)),
                          cv_jeff_accepted=float((oof[y == 1] >= thr).mean()), cv_not_jeff_flagged=float((oof[y == 0] < thr).mean()))
    print(f"study {study} ({name}): threshold {thr:.3f}; training CV AUC {summary[study]['cv_auc_on_training']:.3f}")
write_json(RESULTS / "local_judges.json", summary)
print("wrote results/scores_study1-2.jsonl and results/local_judges.json")

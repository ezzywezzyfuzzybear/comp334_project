"""Shared helpers for the focused four-study design. Every script imports this file.

Paths: this folder is <project>/judges_and_results. Inputs are read from the project folder (impersonator/ etc.);
outputs go only to judges_and_results/data and judges_and_results/results. No existing file is modified.
"""
import json
import math
import re
import sys
from pathlib import Path

FS = Path(__file__).resolve().parent          # <project>/judges_and_results
ROOT = FS.parent                              # <project>
DATA = FS / "data"
RESULTS = FS / "results"
PROMPTS = FS / "prompts"
V2 = ROOT / "impersonator"

SEED = 0
SIZES = ["1000", "5000", "20000", "80000"]
CONDITIONS = ["base", "1000", "5000", "20000", "80000", "thirdparty"]   # the six test fake sets
GIST_PREFIX = "Write an email that says: "    # must match prep_enron.py
SIG = "Best,"
N_JEFF, N_OTHERS, N_FAKES = 200, 200, 100     # training set sizes (constant across the four studies)

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
URL_RE = re.compile(r"https?://\S+|www\.\S+")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\d)")


def read_jsonl(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def write_jsonl(p, rows):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def write_json(p, obj):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(obj, indent=1, ensure_ascii=False), encoding="utf-8")


def need(path, hint):
    if not Path(path).exists():
        sys.exit(f"Missing {path}\n  -> {hint}")


def redact(t):
    return PHONE_RE.sub("[PHONE]", URL_RE.sub("[URL]", EMAIL_RE.sub("[EMAIL]", t or "")))


def normalize(t):
    """Identical formatting for every email a judge sees (risk X2): paragraphs kept, every line break inside a
    paragraph and every run of spaces become one space. Applied to real email, other senders and all fakes alike."""
    t = (t or "").replace("\r\n", "\n").replace("\r", "\n")
    paras = re.split(r"\n[ \t]*\n", t)
    paras = [re.sub(r"\s+", " ", p).strip() for p in paras]
    return "\n\n".join(p for p in paras if p)


def before_sig(t, sig=SIG):
    m = re.search(r"^[ \t]*" + re.escape(sig), t, re.I | re.M)
    return t[: m.start()] if m else t


def rejected(t, sig=SIG, min_words=10):
    """The study's frozen filter, applied to the raw (redacted) text before normalization."""
    return (not t or not t.strip()) or any(ord(c) > 127 for c in t) or len(before_sig(t, sig).split()) < min_words


REFUSAL_RE = re.compile(r"^\s*(I'm sorry|I am sorry|I can't|I cannot|I won't|Sorry, but|I'm not able|I am not able)", re.I)


def looks_like_refusal(t):
    return bool(REFUSAL_RE.search(t or ""))


def toks(t):
    return re.findall(r"\w+|[^\w\s]", (t or "").lower())


def grams(t, n=12):
    """Near-copy check used for pool separation (same as enron_real_only_judge.py)."""
    w = toks(t)
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


def copy_grams(t, n=8, sig=SIG):
    """Copy check used for fakes (same as check_fakes.py: signature cut, lower-case words)."""
    w = re.sub(r"\s+", " ", before_sig(t, sig).lower()).split()
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def words(t):
    return len((t or "").split())


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def binom_p_greater(k, n, p=0.5):
    """One-sided P(X >= k) for X ~ Binomial(n, p)."""
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def mcnemar_exact(b, c):
    """Two-sided exact McNemar p from the discordant counts b and c."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = 2 * sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, p)

"""Check that v2 changed ONLY the prompts: same emails, same splits, same order as v1, and no placeholder gist was used.

Run from the project folder after run_study.py has built impersonator/data_*:
  python verify_v2_splits.py --v1 study --v2 impersonator
"""
import argparse, json, os

ap = argparse.ArgumentParser()
ap.add_argument("--v1", default="study")
ap.add_argument("--v2", default="impersonator")
a = ap.parse_args()

ok = True
ph = {json.loads(l)["gist"] for l in open(f"{a.v2}/gists.jsonl") if json.loads(l).get("placeholder")}
e1 = [json.loads(l)["id"] for l in open(f"{a.v1}/emails.jsonl")]
e2 = [json.loads(l)["id"] for l in open(f"{a.v2}/emails.jsonl")]
print("emails.jsonl same ids, same order:", e1 == e2)
ok &= e1 == e2
for n in (1000, 5000, 20000, 80000):
    for split in ("train", "valid", "test"):
        p1, p2 = f"{a.v1}/data_{n}/{split}.jsonl", f"{a.v2}/data_{n}/{split}.jsonl"
        if not os.path.exists(p2):
            print(f"  data_{n}/{split}: MISSING in v2"); ok = False; continue
        r1 = [json.loads(l)["messages"] for l in open(p1)]
        r2 = [json.loads(l)["messages"] for l in open(p2)]
        same_bodies = [m[1]["content"] for m in r1] == [m[1]["content"] for m in r2]
        prompts_changed = sum(m1[0]["content"] != m2[0]["content"] for m1, m2 in zip(r1, r2))
        used_ph = sum(m[0]["content"].removeprefix("Write an email that says: ") in ph for m in r2)
        print(f"  data_{n}/{split}: {len(r2)} rows, bodies identical to v1: {same_bodies}, "
              f"prompts differ in {prompts_changed}, placeholder gists used: {used_ph}")
        ok &= same_bodies and used_ph == 0 and len(r1) == len(r2)
print("\nRESULT:", "OK, only the prompts changed" if ok else "PROBLEM, do not train until this is fixed")

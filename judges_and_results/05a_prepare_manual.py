"""Step 5 (manual route). Prepare what to give a chat assistant (ChatGPT etc.) so it writes the 100 third-party test fakes.

  python judges_and_results/05a_prepare_manual.py

Writes judges_and_results/manual_third_party/:
  P_emails_upload.txt      the 1,288 P emails (the same Jeff text our impersonator trained on), to upload to the chat
  paste_00_setup.txt       the first message (with the upload)
  paste_01.txt ... paste_10.txt   ten requests each (100 gists in all), one message per file
Then save the assistant's replies as manual_third_party/out_01.txt ... out_10.txt and run 05b_import_manual.py.
"""
import json

from fs_common import FS, DATA, V2, read_jsonl, need

need(DATA / "pools.json", "run step 1 first")
need(DATA / "t_gists.jsonl", "run step 1 first")
pools = json.loads((DATA / "pools.json").read_text())
body = {e["id"]: e["body"] for e in read_jsonl(V2 / "emails.jsonl")}
ex = [body[i] for i in pools["P_ids"]]
out = FS / "manual_third_party"
out.mkdir(exist_ok=True)
(out / "P_emails_upload.txt").write_text("\n\n".join(f"=== Email {i + 1} ===\n{b}" for i, b in enumerate(ex)), encoding="utf-8")
(out / "paste_00_setup.txt").write_text(
    f"The attached file contains {len(ex)} emails written by one person, each starting with a line like \"=== Email 17 ===\".\n"
    "Read all of them. I will then send you short requests, and for each one you will write one new email that this same person "
    "would write. Reply only with the word \"ready\" for now.", encoding="utf-8")
gists = read_jsonl(DATA / "t_gists.jsonl")
assert len(gists) == 100
for b in range(10):
    chunk = gists[10 * b: 10 * (b + 1)]
    lines = "\n\n".join(f"=== {g['idx']} ===\nThe new email should say: {g['gist']}" for g in chunk)
    (out / f"paste_{b + 1:02d}.txt").write_text(
        "Using the emails in the attached file as your examples of this person's writing, write one new email for EACH of the "
        f"{len(chunk)} requests below. Write every email independently, as if it were the only request: match this person's voice, "
        "style, typical length, greeting, sign-off and formatting as closely as you can.\n\n"
        "Output format: before each email put a line containing only its number in the form === 12 === (use the number "
        "given in the request), then the body of the email. No subject lines, no explanations, no quotation marks, nothing else.\n\n"
        + lines + "\n", encoding="utf-8")
print(f"wrote {out}: P_emails_upload.txt ({len(ex)} emails), paste_00_setup.txt, paste_01.txt .. paste_10.txt")

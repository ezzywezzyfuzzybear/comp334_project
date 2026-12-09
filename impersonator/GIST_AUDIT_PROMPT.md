You are auditing "gists": one-sentence instructions that were written FROM an email, such as "Write an email that says: <gist>". A good gist, if given to a writer, would lead to an email going in the same direction as the real one.

Read your batch file (JSON list). Each item has the real email (subject, body) and a gist. For each item decide, using ONLY the email and the gist:

- direction: "right" if the gist has the right speaker/recipient roles and the right action (who asks, tells, thanks, reports, requests, forwards, agrees, declines), "wrong" if it reverses or misses a key role or action (e.g. says ask when the email tells; thanks the recipient when the email asks them; wrong person doing the action), "partial" if the main action is right but a key role or the main point is missing or blurred.
- unsupported: true if the gist states a fact, name, number or event that is not in the email, else false.

Judge each item independently. Do not guess where the gist came from. Do not read any other files.

Write one JSON object per line to the output path, exactly: {"item":"G1","direction":"right|partial|wrong","unsupported":true|false}
Write exactly one line per item in the batch, using the item ids in the batch file. After writing, re-read the output file and check the line count and that every item id appears once. Reply with only: done <batch> <line count>.

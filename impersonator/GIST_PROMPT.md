You are writing short "gists" (one-sentence descriptions) of emails for a research dataset. Every email in your batch was written by the same person, Jeff Dasovich, who is the SENDER of every email. The gist is later used as the instruction "Write an email that says: <gist>", so it must describe what Jeff is saying.

Read the batch file with the Read tool. It is a JSON list of {"n", "id", "body"}. Do not use any other tool except Write at the end. Do not search the web.

For EACH email write exactly one gist:
- One sentence, imperative mood, at most 18 words (aim for 8-16), plain text. Cover the single main point only; leave out secondary points, asides and fine detail.
- Say what Jeff is telling, asking, answering, sending, thanking or deciding, and to whom ONLY if the email itself names or clearly identifies the recipient (a greeting, a name, "the group"). Do not invent names, companies, dates, amounts or facts that are not in the email.
- DIRECTION matters most. Jeff is always the writer. Never name Jeff as the recipient, and never refer to him in the third person (do not write "Jeff" or "the sender"); address the instruction to the writer, e.g. "Tell Alan..." or "Say you are...". Use Ask/Request/Invite only when Jeff asks someone else to do or provide something. Use Tell/Explain/Update/Send/Confirm/Thank/Answer/Forward when Jeff is informing, answering, thanking or passing something on. If the email is Jeff's reply or answer to a question, the gist is the answer, not the question. If the email only forwards or comments on an attachment, say so.
- Start with a varied verb (Tell, Ask, Confirm, Send, Thank, Request, Explain, Suggest, Update, Approve, Forward, Schedule, Answer, Warn, Agree, Report, Propose, Share ...). Never start with "Let".
- Never use the words "assistant", "remind", "email" or "e-mail". Do not quote the email or copy any phrase of more than four words from it.
- If you cannot tell what the email is about, write a cautious generic gist of what you can see; do not guess.

Output: write ONE file, with the Write tool, at the path you are given. It must contain exactly one JSON object per line, in the same order as the batch, with exactly the keys "id" (copied exactly from the batch) and "gist", e.g.
{"id": "abc123", "gist": "Tell the group the lawyers signed the lease this morning."}
No other text in the file. Write one line for EVERY email in the batch, in order, none skipped. After writing, Read the file back and check that it has exactly as many lines as the batch has emails and that each id matches; fix it if not. When done, reply with only: done <batch name> <number of lines>.

# Interview guide - read this before you walk in

## 1. The 30-second pitch (memorise the shape, say it in your own words)
"Recruiters get a lot of repetitive candidate emails - applications, questions about salary or status, reschedule requests.
I built a tool that classifies each email, drafts a reply, and shows it to a recruiter to approve. It never sends anything on its own.
When it isn't confident, it doesn't guess - it routes the email to a human. On my test sets it never sent a wrong draft, though
the rules classifier only gets 50% right on unfamiliar phrasing, so the next step is LLM mode and a bigger test set."

## 2. Learn it in 60 minutes (do these in order)
1. **(5 min)** `streamlit run app.py`. Click through 6-7 emails. Add your own email in the sidebar and watch what happens.
2. **(10 min)** Read `classifier.py` top to bottom. Understand: keywords have weights → scores per category → winner → `confidence = winner / (total + 1)`.
3. **(10 min)** Read `responder.py`. Understand: one template per category; query answers come only from `faq.json`.
4. **(10 min)** Run `python evaluate.py` and `python evaluate.py --holdout`. Read the misclassified list and explain *why* each failed.
5. **(10 min)** Change something yourself: add a keyword, change the threshold to 0.4, rerun evaluate, see what breaks. This is what makes it "yours".
6. **(15 min)** Add 5 emails of your own to `data/holdout_emails.json` and report the new accuracy.

## 3. Questions you'll likely get - and the honest answers
**Why human-in-the-loop?** A wrong email to a candidate hurts the company. AI handles the repetitive 80%; a person owns the final decision.

**How does the classifier work?** Each keyword has a weight. I add up the weights per category; the highest wins. Confidence is the winner's share of all evidence. Under 0.6 → no draft, send to a human.

**Why a threshold of 0.6?** A single "?" scored exactly 0.5 and let three wrong emails through at 0.5. I raised it to 0.6 after seeing that in my holdout test.

**Your accuracy is 50% on the holdout - isn't that bad?** For the rules classifier on unfamiliar phrasing, yes, and I say so in the README. What matters for safety: 9 of 10 were routed to a human and none of the drafted ones were wrong. The next step is LLM mode, which understands paraphrases.

**Why 100% on the sample set then?** I wrote the rules and the sample emails together, so that number isn't a fair test. That's why I made a separate holdout set.

**Rules vs LLM - why both?** Rules are free, instant and explainable; the LLM understands meaning. If the LLM call fails, the app falls back to rules so it never breaks.

**What are the risks of using an LLM here?** Wrong classification (mitigated by confidence + human review), prompt injection from a hostile email (the prompt treats email text as data; human approval is the backstop), and candidate privacy (use only the minimum data, follow company policy).

**How would you improve it?** Benchmark LLM mode, build a bigger labelled set, connect Google Calendar for real slots, learn from recruiter edits.

**How would you measure business value?** Time to first response, % of emails handled without manual drafting, recruiter edit rate, and wrong-draft rate.

## 4. If you don't know something
Say: "I haven't tested that yet, but here's how I'd approach it." Do **not** claim LLM mode results - you haven't run it.
Only say you "built" this if you can explain every file. You now can, if you do the 60-minute plan above.

## 5. Resume bullets (use only what is true)
- Built a human-in-the-loop AI email triage tool (Python, Streamlit) that classifies candidate emails into application / query / reschedule / other and drafts replies for recruiter approval.
- Added confidence-based routing so uncertain emails go to a human; 0 incorrect drafts across 35 test emails, with a held-out set used to expose a 50% rules-classifier accuracy and guide improvements.
- Optional LLM classification with automatic fallback, and Gmail integration that saves drafts only (never sends).

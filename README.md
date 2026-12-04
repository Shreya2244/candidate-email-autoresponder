# 📧 Candidate Email Auto-Responder (human-in-the-loop)

Recruiters spend hours answering the same candidate emails: *"I'm applying"*, *"what's the salary?"*, *"can we reschedule?"*.
This tool classifies each email, drafts a reply, and **a recruiter approves every reply**. Nothing is ever sent automatically.

```
Incoming email → Classify → Confident? ─ no ─► Route to a human recruiter
                                │ yes
                                ▼
                       Draft reply (template + FAQ)
                                ▼
                   Recruiter edits / approves / rejects
```

## Features
- 4 categories: `application`, `query`, `reschedule`, `other` (spam / newsletters / auto-replies → no reply)
- Two classifiers: **rules** (keyword scoring, no API key, every decision explained) and **LLM** (Claude), with automatic fallback to rules if the LLM call fails
- **Confidence threshold (0.6):** unsure emails get no draft and go to a human
- Query replies are answered from `faq.json` only - the tool never invents facts
- Reschedule drafts propose placeholder slots and warn the recruiter to check the real calendar
- Streamlit review dashboard (approve / edit / reject) + optional Gmail integration that saves **drafts only**

## Run it (3 commands)
```bash
pip install streamlit
python evaluate.py          # accuracy report
streamlit run app.py        # review dashboard
```
Optional LLM mode: `pip install anthropic`, set `ANTHROPIC_API_KEY`, then pick "LLM (Claude)" in the sidebar.
Optional Gmail: see the setup steps at the top of `gmail_helper.py` (use a test account).

## Results (measured, rules mode)
| Dataset | Accuracy | Notes |
|---|---|---|
| `sample_emails.json` (25 emails) | 25/25 | **Not a fair test** - the keyword rules were written alongside this data |
| `holdout_emails.json` (10 harder emails, unfamiliar phrasing) | 5/10 (50%) | The honest number for the rules classifier |

The important safety result: on the harder set, **9 of 10 emails were routed to a human** and **0 of the emails that did get a draft were wrong**. The rules fail safe: when they don't understand, they stay quiet.

## Known limitations (and what I'd do next)
- Rules miss paraphrases ("Tuesday no longer works for me"). **Next:** use LLM mode and measure it on the holdout set; I have not benchmarked LLM mode yet.
- 35 test emails is small. **Next:** a larger, labelled set with real (anonymised, consented) data.
- Slot suggestions are placeholders. **Next:** Google Calendar integration for real availability.
- Prompt injection: a hostile email could try to steer the LLM. The prompt marks email text as data, and human approval is the backstop.
- Only English emails.

## Files
| File | Purpose |
|---|---|
| `classifier.py` | Rules + LLM classification, confidence, threshold |
| `responder.py` | Reply templates, FAQ lookup, slot suggestions |
| `faq.json` | Company facts used to answer queries (edit for your company) |
| `app.py` | Streamlit recruiter dashboard |
| `evaluate.py` | Accuracy, precision/recall, misclassified list |
| `gmail_helper.py` | Reads unread Gmail, saves drafts (never sends) |
| `data/` | Synthetic sample + holdout emails (no real people) |

All names and emails in `data/` are fictional.

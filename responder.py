"""Turns a classified email into a DRAFT reply. Nothing here ever sends email."""
import json
import re
from datetime import date, timedelta
from pathlib import Path

COMPANY = "Talent Acquisition Team"
ROLES = ["AI Engineer", "Data Analyst", "ML Intern", "Software Engineer",
         "Business Analyst", "Python Developer", "Data Scientist"]

# Sample FAQ (taken from a public job post). EDIT faq.json for your own company.
FAQ = json.loads((Path(__file__).parent / "faq.json").read_text(encoding="utf-8"))

FAQ_TRIGGERS = {
    "salary": ["salary", "stipend", "compensation", "paid"],
    "location": ["location", "bangalore", "chennai", "remote"],
    "joining": ["joining"],
    "eligibility": ["eligib", "graduat"],
    "engagement": ["contract", "duration", "internship"],
    "documents": ["document"],
}


def first_name(name: str) -> str:
    return name.split()[0] if name else "there"


def find_role(text: str) -> str:
    for role in ROLES:
        if role.lower() in text.lower():
            return role
    return "the position"


def next_slots(n: int = 3, start: date | None = None) -> list[str]:
    """Next n weekdays, each with a different time, as suggested interview slots."""
    day, slots, times = start or date.today(), [], ["11:00 AM", "3:00 PM", "10:30 AM"]
    while len(slots) < n:
        day += timedelta(days=1)
        if day.weekday() < 5:
            slots.append(f"{day.strftime('%a, %d %b %Y')} at {times[len(slots)]}")
    return slots


def _wrap(name: str, body: str) -> str:
    return f"Dear {first_name(name)},\n\n{body}\n\nWarm regards,\n{COMPANY}"


def draft_reply(category: str, email: dict) -> dict | None:
    """Returns {"subject", "body", "needs_input", "note"} or None if no reply is needed."""
    text = f"{email['subject']} {email['body']}"
    subject = "Re: " + email["subject"]
    name = email.get("from_name", "")

    if category == "application":
        role = find_role(text)
        body = (f"Thank you for your interest in {role} and for sharing your profile with us. "
                "We have received your application and our team will review it. "
                "If your profile matches our requirements, a recruiter will contact you "
                "with the next steps.")
        return {"subject": subject, "body": _wrap(name, body), "needs_input": False,
                "note": "Standard acknowledgement."}

    if category == "reschedule":
        slots = "\n".join(f"  - {s}" for s in next_slots())
        body = ("Thank you for letting us know. We understand and are happy to "
                "reschedule your interview. Could you please confirm which of the "
                f"following slots works for you?\n\n{slots}\n\n"
                "If none of these suit you, please suggest a few times and we will "
                "do our best to accommodate.")
        return {"subject": subject, "body": _wrap(name, body), "needs_input": False,
                "note": "Slots are placeholders - recruiter must check real calendar availability."}

    if category == "query":
        lowered = text.lower()
        topics = [t for t, words in FAQ_TRIGGERS.items() if any(w in lowered for w in words)]
        if topics:
            answers = " ".join(FAQ[t] for t in topics)
            body = f"Thank you for reaching out. {answers} Please let us know if you have any other questions."
            return {"subject": subject, "body": _wrap(name, body), "needs_input": False,
                    "note": "Answered from FAQ: " + ", ".join(topics)}
        body = ("Thank you for reaching out. We have noted your question and a "
                "recruiter will get back to you shortly with the details.")
        return {"subject": subject, "body": _wrap(name, body), "needs_input": True,
                "note": "Not in FAQ - recruiter must supply the real answer."}

    return None  # "other": spam / newsletter / thank-you -> no reply

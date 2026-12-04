"""Recruiter review dashboard.  Run:  streamlit run app.py

Flow: pick an email -> app classifies it -> app drafts a reply -> recruiter edits and
Approves / Rejects. Approving only marks the draft as approved (and offers a download);
this demo never sends email.
"""
import json
from pathlib import Path

import streamlit as st

from classifier import CONFIDENCE_THRESHOLD, classify
from responder import draft_reply

DATA = Path(__file__).parent / "data" / "sample_emails.json"
ICONS = {"application": "📄", "query": "❓", "reschedule": "📅", "other": "🗑️"}

st.set_page_config(page_title="Candidate Email Auto-Responder", page_icon="📧", layout="wide")
st.title("📧 Candidate Email Auto-Responder")
st.caption("AI classifies candidate emails and drafts replies. A recruiter approves every reply - nothing is sent automatically.")

if "emails" not in st.session_state:
    st.session_state.emails = json.loads(DATA.read_text(encoding="utf-8"))
    st.session_state.status = {}  # email id -> "approved" | "rejected"

with st.sidebar:
    st.header("Settings")
    mode_label = st.radio("Classifier", ["Rules (no API key)", "LLM (Claude)"],
                          help="LLM mode needs ANTHROPIC_API_KEY. It falls back to rules if the call fails.")
    mode = "llm" if mode_label.startswith("LLM") else "rules"
    st.divider()
    st.subheader("Add your own test email")
    with st.form("new_email", clear_on_submit=True):
        n_name = st.text_input("Candidate name")
        n_subject = st.text_input("Subject")
        n_body = st.text_area("Body")
        if st.form_submit_button("Add") and n_subject and n_body:
            new_id = max(e["id"] for e in st.session_state.emails) + 1
            st.session_state.emails.append({"id": new_id, "from_name": n_name or "Candidate",
                                            "from_email": "test@example.com",
                                            "subject": n_subject, "body": n_body})
            st.rerun()

emails = st.session_state.emails
results = {e["id"]: classify(e["subject"], e["body"], mode) for e in emails}

# ---- summary metrics
approved = sum(1 for v in st.session_state.status.values() if v == "approved")
needs_human = sum(1 for r in results.values() if r["confidence"] < CONFIDENCE_THRESHOLD)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Emails in inbox", len(emails))
c2.metric("Replies approved", approved)
c3.metric("Need a human (low confidence)", needs_human)
c4.metric("Ignored (spam / auto-reply)", sum(1 for r in results.values() if r["category"] == "other"))

left, right = st.columns([2, 3])

with left:
    st.subheader("Inbox")
    options = {e["id"]: f"{ICONS[results[e['id']]['category']]} {e['subject'][:45]}" for e in emails}
    picked = st.radio("Select an email", list(options), format_func=lambda i: options[i], label_visibility="collapsed")

email = next(e for e in emails if e["id"] == picked)
result = results[picked]

with right:
    st.subheader("Email")
    st.markdown(f"**From:** {email['from_name']} &lt;{email['from_email']}&gt;  \n**Subject:** {email['subject']}")
    st.info(email["body"])

    low = result["confidence"] < CONFIDENCE_THRESHOLD
    st.markdown(f"**Classified as:** `{result['category']}` · confidence **{result['confidence']}** · method `{result['method']}`")
    st.caption(f"Why: {result['reason']}")

    if low:
        st.warning("⚠️ Low confidence - no draft generated. Route to a human recruiter.")
    else:
        reply = draft_reply(result["category"], email)
        if reply is None:
            st.success("No reply needed (spam / newsletter / auto-reply / thank-you).")
        else:
            st.subheader("Draft reply")
            st.caption(reply["note"])
            if reply["needs_input"]:
                st.warning("The recruiter must add the real answer before approving.")
            edited = st.text_area("Edit the draft if needed", reply["body"], height=260, key=f"draft_{picked}")
            status = st.session_state.status.get(picked)
            a, b = st.columns(2)
            if a.button("✅ Approve", disabled=reply["needs_input"] and edited == reply["body"], key=f"ok_{picked}"):
                st.session_state.status[picked] = "approved"
                st.rerun()
            if b.button("❌ Reject", key=f"no_{picked}"):
                st.session_state.status[picked] = "rejected"
                st.rerun()
            if status == "approved":
                st.success("Approved. In production this is where the recruiter would send it from Gmail.")
                st.download_button("Download approved reply", f"Subject: {reply['subject']}\n\n{edited}",
                                   file_name=f"reply_{picked}.txt")
            elif status == "rejected":
                st.error("Rejected - nothing will be sent.")

"""Optional: connect to a real Gmail inbox. Reads unread mail and saves replies as DRAFTS.

It NEVER sends email. It asks only for the 'readonly' and 'compose' scopes
(compose can create drafts; this file contains no send call).

Setup (one time):
  1. Google Cloud Console -> create a project -> enable "Gmail API".
  2. OAuth consent screen (External, add yourself as a test user).
  3. Credentials -> Create OAuth client ID -> Desktop app -> download as credentials.json
     and put it next to this file.
  4. pip install google-api-python-client google-auth-oauthlib
  5. python gmail_helper.py   (a browser opens the first time; token.json is saved)

Use a TEST Gmail account, not a real candidate mailbox.
"""
import base64
import re
from email.message import EmailMessage

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.compose",
]


def get_service():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    import os

    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.json", "w") as f:
            f.write(creds.to_json())
    return build("gmail", "v1", credentials=creds)


def _header(headers, name):
    for h in headers:
        if h["name"].lower() == name.lower():
            return h["value"]
    return ""


def _plain_text(payload) -> str:
    if payload.get("mimeType") == "text/plain" and payload.get("body", {}).get("data"):
        return base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", "ignore")
    for part in payload.get("parts", []) or []:
        text = _plain_text(part)
        if text:
            return text
    return ""


def fetch_unread(service, max_results: int = 10) -> list[dict]:
    """Return unread inbox emails in the same dict shape the sample data uses."""
    resp = service.users().messages().list(
        userId="me", q="is:unread label:inbox", maxResults=max_results).execute()
    emails = []
    for ref in resp.get("messages", []):
        msg = service.users().messages().get(userId="me", id=ref["id"], format="full").execute()
        headers = msg["payload"]["headers"]
        sender = _header(headers, "From")
        match = re.match(r'\s*"?([^"<]*)"?\s*<([^>]+)>', sender)
        emails.append({
            "id": ref["id"],
            "threadId": msg["threadId"],
            "from_name": match.group(1).strip() if match else sender,
            "from_email": match.group(2) if match else sender,
            "subject": _header(headers, "Subject"),
            "body": _plain_text(msg["payload"]) or msg.get("snippet", ""),
        })
    return emails


def save_draft(service, to_email: str, subject: str, body: str, thread_id: str | None = None) -> str:
    """Create a Gmail DRAFT (not sent). Returns the draft id."""
    message = EmailMessage()
    message.set_content(body)
    message["To"] = to_email
    message["Subject"] = subject
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
    payload = {"message": {"raw": raw}}
    if thread_id:
        payload["message"]["threadId"] = thread_id
    draft = service.users().drafts().create(userId="me", body=payload).execute()
    return draft["id"]


if __name__ == "__main__":
    from classifier import CONFIDENCE_THRESHOLD, classify
    from responder import draft_reply

    svc = get_service()
    for mail in fetch_unread(svc, 5):
        result = classify(mail["subject"], mail["body"], "rules")
        reply = draft_reply(result["category"], mail)
        print(f"[{result['category']} {result['confidence']}] {mail['subject']}")
        if reply and result["confidence"] >= CONFIDENCE_THRESHOLD:
            draft_id = save_draft(svc, mail["from_email"], reply["subject"], reply["body"], mail["threadId"])
            print("   -> draft saved:", draft_id)
        else:
            print("   -> left for a human")

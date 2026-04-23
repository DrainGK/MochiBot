"""
send_report.py
--------------
Sends an email via Gmail API with:
  - Body: Markdown rendered as HTML
  - Attachments: one or more PDF files

Usage (standalone):
    python send_report.py \
        --to recipient@example.com \
        --subject "MochiBot Report" \
        --body report_EN.md \
        --attach output/report_EN.pdf output/report_JA.pdf
"""

import argparse
import base64
import os
import sys
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

import markdown

# Google API
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# ─────────────────────────────────────────────
#  CONFIG
# ─────────────────────────────────────────────

SCOPES = ["https://www.googleapis.com/auth/gmail.send", "https://www.googleapis.com/auth/gmail.metadata"]
SCOPES_DIR = Path(__file__).resolve().parent
CREDENTIALS_FILE = str(SCOPES_DIR / "credentials.json")
TOKEN_FILE = str(SCOPES_DIR / "token.json")

EMAIL_CSS = """
<style>
  body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
         font-size: 14px; line-height: 1.7; color: #1a1a1a; max-width: 700px; margin: 0 auto; padding: 24px; }
  h1 { font-size: 22px; color: #111; border-bottom: 2px solid #1a4f8a; padding-bottom: 8px; margin-bottom: 20px; }
  h2 { font-size: 16px; color: #1a4f8a; margin-top: 24px; margin-bottom: 8px; }
  h3 { font-size: 14px; color: #444; margin-top: 16px; }
  table { width: 100%; border-collapse: collapse; font-size: 13px; margin: 14px 0; }
  thead tr { background: #1a4f8a; color: white; }
  thead th { padding: 7px 10px; text-align: left; }
  tbody tr:nth-child(even) { background: #f7f7f7; }
  tbody td { padding: 6px 10px; border-bottom: 1px solid #e8e8e8; }
  blockquote { border-left: 3px solid #1a4f8a; background: #eef4fb;
               margin: 12px 0; padding: 8px 14px; border-radius: 0 4px 4px 0; color: #444; }
  code { background: #f4f4f4; padding: 1px 5px; border-radius: 3px; font-size: 12px; }
  pre  { background: #f4f4f4; border-left: 3px solid #1a4f8a; padding: 10px 14px;
         font-size: 12px; overflow: auto; }
  ul, ol { padding-left: 20px; }
  li { margin-bottom: 4px; }
  hr { border: none; border-top: 1px solid #e0e0e0; margin: 20px 0; }
  .footer { margin-top: 32px; padding-top: 12px; border-top: 1px solid #eee;
            font-size: 12px; color: #999; }
</style>
"""


# ─────────────────────────────────────────────
#  AUTH
# ─────────────────────────────────────────────

def get_gmail_service():
    """Authenticate and return Gmail API service. Opens browser on first run."""
    creds = None

    if not Path(CREDENTIALS_FILE).exists():
        print(f"[ERROR] '{CREDENTIALS_FILE}' not found in report_pipeline/ folder.", file=sys.stderr)
        print("        Download it from Google Cloud Console → APIs & Services → Credentials.", file=sys.stderr)
        sys.exit(1)

    # Reuse existing token
    if Path(TOKEN_FILE).exists():
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    # Refresh or re-authenticate
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            print("[AUTH] Opening browser for Gmail authorization (one-time only)...")
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)

        # Save for next run
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())
        print(f"[AUTH] Token saved to '{TOKEN_FILE}' - won't ask again.")

    return build("gmail", "v1", credentials=creds)


# ─────────────────────────────────────────────
#  EMAIL BUILDER
# ─────────────────────────────────────────────

def md_to_html_body(md_path: str) -> str:
    """Convert Markdown file to styled HTML for email body."""
    text = Path(md_path).read_text(encoding="utf-8")
    extensions = [
        "markdown.extensions.tables",
        "markdown.extensions.fenced_code",
        "markdown.extensions.nl2br",
        "markdown.extensions.sane_lists",
    ]
    body_html = markdown.markdown(text, extensions=extensions)
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="UTF-8">{EMAIL_CSS}</head>
<body>
{body_html}
<div class="footer">Generated automatically by RiskModel Report Pipeline</div>
</body>
</html>"""


def build_message(
    sender: str,
    to: str,
    subject: str,
    body_md_path: str,
    attachments: list[str],
) -> dict:
    """Build a MIME email with HTML body and PDF attachments."""
    msg = MIMEMultipart("mixed")
    msg["To"] = to
    msg["From"] = sender
    msg["Subject"] = subject

    # HTML body
    html_body = md_to_html_body(body_md_path)
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    # PDF attachments
    for pdf_path in attachments:
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            print(f"[WARN] Attachment not found, skipping: {pdf_path}", file=sys.stderr)
            continue
        with open(pdf_path, "rb") as f:
            part = MIMEApplication(f.read(), _subtype="pdf")
            part.add_header("Content-Disposition", "attachment", filename=pdf_path.name)
            msg.attach(part)
        print(f"[OK]   Attached: {pdf_path.name}")

    # Encode for Gmail API
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    return {"raw": raw}


# ─────────────────────────────────────────────
#  SEND
# ─────────────────────────────────────────────

def send_email(
    to: str,
    subject: str,
    body_md_path: str,
    attachments: list[str],
) -> None:
    service = get_gmail_service()

    # Get authenticated user's email as sender
    profile = service.users().getProfile(userId="me").execute()
    sender = profile["emailAddress"]
    print(f"[INFO] Sending from: {sender}")
    print(f"[INFO] To:           {to}")
    print(f"[INFO] Subject:      {subject}")

    message = build_message(sender, to, subject, body_md_path, attachments)

    try:
        result = service.users().messages().send(userId="me", body=message).execute()
        print(f"[OK]   Email sent! Message ID: {result['id']}")
    except HttpError as e:
        print(f"[ERROR] Gmail API error: {e}", file=sys.stderr)
        sys.exit(1)


# ─────────────────────────────────────────────
#  CLI
# ─────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Send report email via Gmail API.")
    parser.add_argument("--to",      required=True, help="Recipient email address")
    parser.add_argument("--subject", required=True, help="Email subject")
    parser.add_argument("--body",    required=True, help="Markdown file for email body")
    parser.add_argument("--attach",  nargs="*", default=[], help="PDF files to attach")
    args = parser.parse_args()

    send_email(
        to=args.to,
        subject=args.subject,
        body_md_path=args.body,
        attachments=args.attach,
    )


if __name__ == "__main__":
    main()
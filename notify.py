"""Step 4 – Deliver the shortlist: Telegram (recommended), e-mail, or WhatsApp.

Each channel is enabled only if its environment variables are set.
"""
import os
import smtplib
from email.message import EmailMessage
from pathlib import Path

import requests


# ---------- Telegram (free, easiest) ----------
def send_telegram(text: str, attachment: Path | None = None) -> None:
    token, chat = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if not (token and chat):
        return
    api = f"https://api.telegram.org/bot{token}"
    for i in range(0, len(text), 4000):             # Telegram limit is 4096 chars
        requests.post(f"{api}/sendMessage", timeout=30, data={
            "chat_id": chat, "text": text[i:i + 4000],
            "parse_mode": "HTML", "disable_web_page_preview": True,
        }).raise_for_status()
    if attachment and attachment.exists():
        with attachment.open("rb") as f:
            requests.post(f"{api}/sendDocument", timeout=60,
                          data={"chat_id": chat, "caption": "Full research reports"},
                          files={"document": (attachment.name, f)}).raise_for_status()


# ---------- E-mail (Gmail App Password or any SMTP) ----------
def send_email(subject: str, body: str, attachment: Path | None = None) -> None:
    host, user, pwd, to = (os.getenv(k) for k in
                           ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "EMAIL_TO"))
    if not (host and user and pwd and to):
        return
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = subject, user, to
    msg.set_content(body)
    if attachment and attachment.exists():
        msg.add_attachment(attachment.read_bytes(), maintype="text",
                           subtype="markdown", filename=attachment.name)
    with smtplib.SMTP_SSL(host, int(os.getenv("SMTP_PORT", "465"))) as s:
        s.login(user, pwd)
        s.send_message(msg)


# ---------- WhatsApp via Twilio (optional, paid / sandbox) ----------
def send_whatsapp(text: str) -> None:
    sid, tok = os.getenv("TWILIO_SID"), os.getenv("TWILIO_TOKEN")
    frm, to = os.getenv("TWILIO_WHATSAPP_FROM"), os.getenv("WHATSAPP_TO")
    if not (sid and tok and frm and to):
        return
    for i in range(0, len(text), 1500):             # WhatsApp body limit ~1600
        requests.post(f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
                      auth=(sid, tok), timeout=30,
                      data={"From": f"whatsapp:{frm}", "To": f"whatsapp:{to}",
                            "Body": text[i:i + 1500]}).raise_for_status()


def broadcast(subject: str, html_text: str, plain_text: str, attachment: Path | None) -> None:
    errors = []
    for fn, args in ((send_telegram, (html_text, attachment)),
                     (send_email, (subject, plain_text, attachment)),
                     (send_whatsapp, (plain_text,))):
        try:
            fn(*args)
        except Exception as e:                       # one channel failing shouldn't kill others
            errors.append(f"{fn.__name__}: {e}")
    if errors:
        print("Notification errors:", *errors, sep="\n  ")

"""
email_service.py – Send payment approval requests to the supervisor.
Uses SMTP (Gmail-compatible). Approval links point back to the Streamlit app.
"""
import smtplib
import secrets
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime
from pathlib import Path

from src.config import (
    SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD,
    REVIEWER_EMAIL, APP_BASE_URL
)


def _generate_token(milestone_id: int) -> str:
    """Simple signed token: milestone_id + random hex."""
    return f"{milestone_id}_{secrets.token_urlsafe(16)}"


def build_approval_email(milestone: dict) -> tuple[str, str]:
    """Return (subject, html_body) for a payment approval request."""
    approve_url = (f"{APP_BASE_URL}/Approval?"
                   f"milestone_id={milestone['id']}&action=approve")
    reject_url = (f"{APP_BASE_URL}/Approval?"
                  f"milestone_id={milestone['id']}&action=reject")

    due = milestone["due_date"]
    amount = f"{milestone['currency']} {float(milestone['amount']):,.2f}"

    subject = (f"[LegalMind] Payment Approval Required – "
               f"{milestone['contract_title']} | Phase {milestone['phase_number']}")

    html = f"""
<!DOCTYPE html>
<html>
<head>
  <style>
    body {{ font-family: Arial, sans-serif; color: #333; max-width: 600px; margin: auto; }}
    .header {{ background: #1a3a5c; color: white; padding: 20px; border-radius: 8px 8px 0 0; }}
    .body {{ padding: 24px; border: 1px solid #ddd; border-top: none; }}
    .highlight {{ background: #f0f4ff; border-left: 4px solid #1a3a5c;
                  padding: 12px 16px; margin: 16px 0; border-radius: 4px; }}
    table {{ width: 100%; border-collapse: collapse; margin: 16px 0; }}
    th {{ background: #1a3a5c; color: white; padding: 10px; text-align: left; }}
    td {{ padding: 10px; border-bottom: 1px solid #eee; }}
    .btn {{ display: inline-block; padding: 12px 28px; border-radius: 6px;
             font-weight: bold; text-decoration: none; margin: 8px 4px; }}
    .approve {{ background: #2d8c4e; color: white; }}
    .reject  {{ background: #c0392b; color: white; }}
    .footer {{ font-size: 11px; color: #888; padding: 12px; text-align: center; }}
  </style>
</head>
<body>
  <div class="header">
    <h2 style="margin:0">⚖️ LegalMind — Payment Approval Request</h2>
  </div>
  <div class="body">
    <p>A payment milestone requires your approval before processing.</p>

    <div class="highlight">
      <strong>Action Required:</strong> Please review and approve or reject this payment
      by <strong>{due}</strong>.
    </div>

    <table>
      <tr><th colspan="2">Milestone Details</th></tr>
      <tr><td><strong>Contract</strong></td><td>{milestone['contract_title']}</td></tr>
      <tr><td><strong>Party A</strong></td><td>{milestone.get('party_a', '—')}</td></tr>
      <tr><td><strong>Party B</strong></td><td>{milestone.get('party_b', '—')}</td></tr>
      <tr><td><strong>Phase</strong></td><td>{milestone['phase_number']}</td></tr>
      <tr><td><strong>Description</strong></td><td>{milestone['description']}</td></tr>
      <tr><td><strong>Amount</strong></td><td><strong>{amount}</strong></td></tr>
      <tr><td><strong>Due Date</strong></td><td>{due}</td></tr>
      <tr><td><strong>Status</strong></td><td>{milestone['status'].capitalize()}</td></tr>
    </table>

    <p style="text-align:center; margin-top: 24px;">
      <a href="{approve_url}" class="btn approve">✅ Approve Payment</a>
      &nbsp;&nbsp;
      <a href="{reject_url}" class="btn reject">❌ Reject / Request Review</a>
    </p>

    <p>Or log in to the <a href="{APP_BASE_URL}/Approval">LegalMind dashboard</a>
    to view full contract details before deciding.</p>
  </div>
  <div class="footer">
    LegalMind – AI Contract Management System &nbsp;|&nbsp;
    This is an automated message. Do not reply to this email.
    &nbsp;|&nbsp; Generated {datetime.now().strftime('%d %b %Y %H:%M')}
  </div>
</body>
</html>
"""
    return subject, html


def send_approval_email(milestone: dict) -> bool:
    """
    Send a payment approval request email to the reviewer.
    Returns True on success, False on failure.
    """
    if not all([SMTP_USER, SMTP_PASSWORD, REVIEWER_EMAIL]):
        print("[Email] SMTP credentials not configured – skipping email send.")
        print(f"[Email] Would notify: {REVIEWER_EMAIL} for milestone {milestone['id']}")
        return False

    subject, html_body = build_approval_email(milestone)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"LegalMind <{SMTP_USER}>"
    msg["To"] = REVIEWER_EMAIL

    msg.attach(MIMEText(html_body, "html"))

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SMTP_USER, REVIEWER_EMAIL, msg.as_string())
        print(f"[Email] ✓ Approval request sent to {REVIEWER_EMAIL} "
              f"for milestone {milestone['id']}")
        return True
    except Exception as e:
        print(f"[Email] ✗ Failed to send email: {e}")
        return False


def send_decision_notification(milestone: dict, action: str, reason: str = "") -> bool:
    """Notify relevant parties after approval/rejection."""
    if not all([SMTP_USER, SMTP_PASSWORD]):
        return False

    icon = "✅" if action == "approved" else "❌"
    colour = "#2d8c4e" if action == "approved" else "#c0392b"
    amount = f"{milestone['currency']} {float(milestone['amount']):,.2f}"

    subject = (f"[LegalMind] Payment {action.capitalize()} – "
               f"{milestone['contract_title']} | Phase {milestone['phase_number']}")

    html = f"""
<html><body style="font-family:Arial;color:#333;max-width:600px;margin:auto;">
  <div style="background:{colour};color:white;padding:20px;border-radius:8px 8px 0 0;">
    <h2 style="margin:0">{icon} Payment {action.capitalize()}</h2>
  </div>
  <div style="padding:24px;border:1px solid #ddd;border-top:none;">
    <p>The following payment milestone has been <strong>{action}</strong>:</p>
    <ul>
      <li><strong>Contract:</strong> {milestone['contract_title']}</li>
      <li><strong>Phase {milestone['phase_number']}:</strong> {milestone['description']}</li>
      <li><strong>Amount:</strong> {amount}</li>
      <li><strong>Due:</strong> {milestone['due_date']}</li>
      {"<li><strong>Reason:</strong> " + reason + "</li>" if reason else ""}
    </ul>
    <p>Log in to <a href="{APP_BASE_URL}">LegalMind</a> for full details.</p>
  </div>
</body></html>
"""
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"LegalMind <{SMTP_USER}>"
    msg["To"] = REVIEWER_EMAIL
    msg.attach(MIMEText(html, "html"))

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SMTP_USER, REVIEWER_EMAIL, msg.as_string())
        return True
    except Exception as e:
        print(f"[Email] ✗ Notification failed: {e}")
        return False

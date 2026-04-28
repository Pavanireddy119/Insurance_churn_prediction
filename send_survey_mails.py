"""Send vehicle insurance renewal survey mails from the CSV dataset."""

from __future__ import annotations
import csv
import os
import smtplib
import socket
import sys
import threading
import time
from dataclasses import dataclass
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path
from typing import Iterable
from urllib.parse import quote, urlparse

from insurance_retention_system import CustomerDetails, generate_survey_message


DATASET_PATH = Path("survey_mail_dataset.csv")
SURVEY_PORT = 800
PRIVATE_HOSTS = {"127.0.0.1", "localhost"}
PRIVATE_PREFIXES = ("10.", "172.16.", "172.17.", "172.18.", "172.19.", "172.2", "172.30.", "172.31.", "192.168.")


@dataclass(frozen=True)
class MailSettings:
    smtp_host: str
    smtp_port: int
    smtp_user: str
    smtp_password: str
    sender_email: str
    sender_name: str


def load_dotenv(path: Path = Path(".env")) -> None:
    """Small .env loader so the project does not need extra packages."""
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def load_mail_settings() -> MailSettings:
    load_dotenv()
    required = [
        "SMTP_HOST",
        "SMTP_PORT",
        "SMTP_USER",
        "SMTP_PASSWORD",
        "SENDER_EMAIL",
    ]
    missing = [key for key in required if not os.getenv(key)]
    if missing:
        raise RuntimeError(
            "Missing mail settings in .env: "
            + ", ".join(missing)
            + ". Fill these values before sending real survey mails."
        )

    return MailSettings(
        smtp_host=os.environ["SMTP_HOST"],
        smtp_port=int(os.environ["SMTP_PORT"]),
        smtp_user=os.environ["SMTP_USER"],
        smtp_password=os.environ["SMTP_PASSWORD"].replace(" ", ""),
        sender_email=os.environ["SENDER_EMAIL"],
        sender_name=os.getenv("SENDER_NAME", "Vehicle Insurance Renewal Team"),
    )


def load_pending_recipients(dataset_path: Path = DATASET_PATH) -> list[dict[str, str]]:
    with dataset_path.open(newline="", encoding="utf-8") as csv_file:
        recipients = list(csv.DictReader(csv_file))

    return [
        row
        for row in recipients
        if row.get("has_responded", "").strip().lower() not in {"true", "yes", "1"}
    ]


def load_all_recipients(dataset_path: Path = DATASET_PATH) -> list[dict[str, str]]:
    with dataset_path.open(newline="", encoding="utf-8") as csv_file:
        return list(csv.DictReader(csv_file))


def calculate_customer_problem_score(row: dict[str, str]) -> float:
    """Calculate a risk/problem score for prioritizing follow-up mails.
    
    Higher score = more problems/higher priority for follow-up.
    Factors: premium amount, days until expiry, policy type.
    """
    score = 0.0
    
    # Factor 1: Premium amount (normalized to 0-40 points)
    try:
        premium = float(row.get("premium", 0))
        # Higher premium = more valuable customer at risk
        score += min(premium / 1000, 40)
    except (ValueError, TypeError):
        pass
    
    # Factor 2: Days until expiry (normalized to 0-40 points)
    try:
        expiry_date = datetime.strptime(row.get("expiry", ""), "%Y-%m-%d").date()
        days_until_expiry = (expiry_date - datetime.now().date()).days
        if days_until_expiry < 0:
            score += 40  # Already expired = highest priority
        else:
            # Closer to expiry = higher score
            score += max(0, 40 - (days_until_expiry / 100))
    except (ValueError, TypeError):
        pass
    
    # Factor 3: Policy type (0-20 points)
    policy = row.get("policy", "").lower()
    if "commercial" in policy or "business" in policy:
        score += 20  # Commercial policies are higher value
    elif "comprehensive" in policy:
        score += 15
    elif "two wheeler" in policy or "bike" in policy:
        score += 5
    else:
        score += 10  # Default
    
    return score


def load_non_respondents(dataset_path: Path = DATASET_PATH) -> list[dict[str, str]]:
    """Load customers who haven't responded to survey, sorted by problem score."""
    with dataset_path.open(newline="", encoding="utf-8") as csv_file:
        recipients = list(csv.DictReader(csv_file))
    
    non_respondents = [
        row
        for row in recipients
        if row.get("has_responded", "").strip().lower() not in {"true", "yes", "1"}
    ]
    
    # Sort by problem score (descending - highest priority first)
    non_respondents.sort(
        key=lambda row: calculate_customer_problem_score(row),
        reverse=True
    )
    
    return non_respondents


def build_survey_email(row: dict[str, str], settings: MailSettings) -> EmailMessage:
    customer = CustomerDetails(
        name=row["name"],
        policy=row["policy"],
        premium=float(row["premium"]),
        expiry=row["expiry"],
    )
    survey_link = build_survey_link(row["customer_id"])
    body = generate_survey_message(customer, survey_link)

    message = EmailMessage()
    message["From"] = f"{settings.sender_name} <{settings.sender_email}>"
    message["To"] = row["email"]
    message["Subject"] = f"Quick renewal survey for your {row['policy']}"
    message.set_content(body)
    # HTML part improves click reliability in mail clients that do not auto-link plain text.
    escaped_body = body.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br>")
    message.add_alternative(
        (
            "<html><body>"
            f"<p>{escaped_body}</p>"
            "</body></html>"
        ),
        subtype="html",
    )
    return message


def build_followup_email(row: dict[str, str], settings: MailSettings) -> EmailMessage:
    """Build a follow-up survey email for non-respondents."""
    customer = CustomerDetails(
        name=row["name"],
        policy=row["policy"],
        premium=float(row["premium"]),
        expiry=row["expiry"],
    )
    survey_link = build_survey_link(row["customer_id"])
    
    # Follow-up message with urgency
    followup_body = (
        f"Hi {customer.name},\n\n"
        f"We noticed you haven't yet responded to our renewal survey for your {customer.policy}.\n"
        f"Your policy expires on {customer.expiry}, so we'd love to hear from you soon.\n\n"
        f"Please take 1 minute to share your feedback:\n{survey_link}\n\n"
        "This helps us serve you better.\n\n"
        "Thank you for your time."
    )
    
    message = EmailMessage()
    message["From"] = f"{settings.sender_name} <{settings.sender_email}>"
    message["To"] = row["email"]
    message["Subject"] = f"Urgent: Please respond to renewal survey - {row['policy']}"
    message.set_content(followup_body)
    
    # HTML part
    escaped_body = followup_body.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br>")
    message.add_alternative(
        (
            "<html><body>"
            f"<p>{escaped_body}</p>"
            "</body></html>"
        ),
        subtype="html",
    )
    return message


def send_followup_mails(settings: MailSettings) -> int:
    """Send follow-up mails to non-respondents, prioritized by customer problem score."""
    non_respondents = load_non_respondents()
    
    if not non_respondents:
        print("No non-respondents found. All customers have responded to the survey!")
        return 0
    
    print(f"Found {len(non_respondents)} non-respondents. Sending follow-up mails prioritized by risk...")
    print("=" * 72)
    
    sent_count = 0
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as smtp:
        smtp.starttls()
        smtp.login(settings.smtp_user, settings.smtp_password)
        for idx, recipient in enumerate(non_respondents, 1):
            score = calculate_customer_problem_score(recipient)
            message = build_followup_email(recipient, settings)
            smtp.send_message(message)
            sent_count += 1
            print(f"[{idx}] Risk Score: {score:.1f} | {recipient['name']} <{recipient['email']}> | "
                  f"Policy expires: {recipient['expiry']}")
    
    print("=" * 72)
    return sent_count



def local_survey_server_required(recipients: Iterable[dict[str, str]]) -> bool:
    base_url = get_survey_base_url()
    return is_private_survey_url(base_url)


def is_local_survey_server_running(host: str = "127.0.0.1", port: int = SURVEY_PORT) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(1)
        return sock.connect_ex((host, port)) == 0


def start_local_survey_server() -> None:
    from start_survey_server import run_server

    thread = threading.Thread(
        target=lambda: run_server(open_browser=False),
        name="survey-server",
    )
    thread.start()


def ensure_local_survey_server_running() -> None:
    if is_local_survey_server_running():
        return

    print("Survey server is not running. Starting it now...")
    start_local_survey_server()
    for _ in range(10):
        time.sleep(0.5)
        if is_local_survey_server_running():
            print(f"Survey server started at {get_survey_base_url()}")
            return

    raise RuntimeError(
        "Could not start the survey server automatically. "
        "Open a new PowerShell window and run: python start_survey_server.py"
    )


def get_local_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def get_survey_base_url() -> str:
    load_dotenv()
    configured_url = os.getenv("SURVEY_BASE_URL", "").strip().rstrip("/")
    if configured_url:
        parsed = urlparse(configured_url)
        host = (parsed.hostname or "").lower()
        if host in PRIVATE_HOSTS:
            # Localhost links in emails often fail on phones/other devices.
            port = parsed.port or SURVEY_PORT
            return f"http://{get_local_ip()}:{port}"
        return configured_url
    return f"http://{get_local_ip()}:{SURVEY_PORT}"


def is_private_survey_url(base_url: str) -> bool:
    host = urlparse(base_url).hostname or ""
    return host in PRIVATE_HOSTS or host.startswith(PRIVATE_PREFIXES)


def is_using_google_forms() -> bool:
    """Check if Google Forms is configured as the survey method."""
    load_dotenv()
    google_form_url = os.getenv("GOOGLE_FORM_URL", "").strip()
    return bool(google_form_url)


def get_google_form_url(customer_id: str = "") -> str:
    """Get the Google Form URL, optionally pre-filled with customer ID.
    
    Args:
        customer_id: Optional customer ID to pre-fill in the form
        
    Returns:
        Google Form URL with optional pre-filled customer ID parameter
    """
    load_dotenv()
    base_url = os.getenv("GOOGLE_FORM_URL", "").strip()
    if not base_url:
        raise RuntimeError(
            "GOOGLE_FORM_URL not configured in .env file.\n"
            "See GOOGLE_FORMS_SETUP.md for instructions."
        )
    
    # If customer_id is provided, add it as a URL parameter
    # Note: To fully pre-fill, you'd need the field ID from Google Forms
    # For now, we'll just append the customer ID as a parameter that can be used
    if customer_id:
        encoded_customer_id = quote(str(customer_id).strip(), safe="")
        # Append customer ID - users will need to fill it in or you can use entry IDs
        # Format: ?usp=pp_url&entry=FIELD_ID=VALUE
        # This is a basic approach - the form will still display the field
        return f"{base_url}?customer_id={encoded_customer_id}"
    
    return base_url


def assert_public_survey_url_for_real_mail() -> None:
    load_dotenv()
    allow_local = os.getenv("ALLOW_LOCAL_SURVEY_LINKS", "").lower() in {"1", "true", "yes"}
    base_url = get_survey_base_url()
    if allow_local or not is_private_survey_url(base_url):
        return

    raise RuntimeError(
        "Survey links are still local/private and will not open for other people.\n"
        f"Current survey URL: {base_url}\n"
        "Fix: host the app publicly, then add this to .env:\n"
        "SURVEY_BASE_URL=https://your-public-app-url\n"
        "For laptop-only demo, add ALLOW_LOCAL_SURVEY_LINKS=true."
    )


def build_survey_link(customer_id: str) -> str:
    """Build the survey link using Google Forms if configured, otherwise use local server.
    
    Args:
        customer_id: The customer ID to include in the survey link
        
    Returns:
        Full survey URL
    """
    if is_using_google_forms():
        return get_google_form_url(customer_id)
    
    # Fallback to local survey server
    encoded_customer_id = quote(str(customer_id).strip(), safe="")
    return f"{get_survey_base_url()}/survey/{encoded_customer_id}"


def get_company_dashboard_url() -> str:
    return f"{get_survey_base_url()}/company_dashboard"


def send_survey_mails(recipients: Iterable[dict[str, str]], settings: MailSettings) -> int:
    recipients = list(recipients)

    sent_count = 0
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as smtp:
        smtp.starttls()
        smtp.login(settings.smtp_user, settings.smtp_password)
        for recipient in recipients:
            message = build_survey_email(recipient, settings)
            smtp.send_message(message)
            sent_count += 1
            print(f"Sent survey mail to {recipient['name']} <{recipient['email']}>")
    return sent_count


def preview_survey_mails(recipients: Iterable[dict[str, str]]) -> None:
    if is_using_google_forms():
        print("=" * 72)
        print("Using Google Forms for survey collection.")
        print("Sample survey link that will be sent to customers:")
        print(get_google_form_url("SAMPLE_CUSTOMER_ID"))
        print("=" * 72)
        print("\nNote: Make sure your Google Form has these fields:")
        print("  1. Customer ID (short answer)")
        print("  2. How satisfied are you? (multiple choice: 5-1)")
        print("  3. Do you plan to renew? (multiple choice)")
        print("  4. Main reason (paragraph)")
        print("=" * 72)
        return
    
    base_url = get_survey_base_url()
    if is_private_survey_url(base_url):
        print("=" * 72)
        print("WARNING: This preview is using a private/local survey URL.")
        print("Other people cannot open it unless they are on the same reachable network.")
        print("For real users, deploy the app and set SURVEY_BASE_URL=https://your-public-app-url")

    preview_settings = MailSettings(
        smtp_host="",
        smtp_port=0,
        smtp_user="",
        smtp_password="",
        sender_email="sender@example.com",
        sender_name="Vehicle Insurance Renewal Team",
    )
    for recipient in recipients:
        message = build_survey_email(recipient, preview_settings)
        print("=" * 72)
        print(f"To: {message['To']}")
        print(f"Subject: {message['Subject']}")
        if message.is_multipart():
            text_part = message.get_body(preferencelist=("plain",))
            preview_body = text_part.get_content().strip() if text_part else ""
        else:
            preview_body = message.get_content().strip()
        print(preview_body)


def main() -> None:
    all_recipients = load_all_recipients()

    if "--preview" in os.sys.argv:
        preview_survey_mails(all_recipients)
        print("=" * 72)
        if is_using_google_forms():
            print(f"Google Form: {get_google_form_url()}")
        else:
            print(f"Company dashboard: {get_company_dashboard_url()}")
        return
    
    if "--followup" in sys.argv:
        # Send follow-up mails to non-respondents prioritized by risk
        settings = load_mail_settings()
        sent_count = send_followup_mails(settings)
        print(f"Done. Sent {sent_count} follow-up mail(s) to non-respondents (prioritized by problem score).")
        return

    # Only check for local server if NOT using Google Forms
    if not is_using_google_forms():
        assert_public_survey_url_for_real_mail()
        if local_survey_server_required(all_recipients):
            ensure_local_survey_server_running()
    else:
        print("Using Google Forms for survey collection.")

    if not all_recipients:
        print("No recipients found in the dataset.")
        return

    settings = load_mail_settings()
    sent_count = send_survey_mails(all_recipients, settings)
    print(f"Done. Sent {sent_count} survey mail(s) to all recipients.")
    
    if is_using_google_forms():
        print("Responses will be collected in your Google Form.")
        print("Download responses from the form's 'Responses' tab as CSV.")
        print(f"Google Form: {get_google_form_url()}")
    else:
        print("When customers submit the survey, agents will automatically predict churn and send return mails.")
        print(f"Company dashboard: {get_company_dashboard_url()}")
        print("Keep this terminal open. Press Ctrl+C only after survey testing is finished.")


if __name__ == "__main__":
    main()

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
from email.message import EmailMessage
from pathlib import Path
from typing import Iterable
from urllib.parse import urlparse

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


def build_survey_email(row: dict[str, str], settings: MailSettings) -> EmailMessage:
    customer = CustomerDetails(
        name=row["name"],
        policy=row["policy"],
        premium=float(row["premium"]),
        expiry=row["expiry"],
    )
    body = generate_survey_message(customer, build_survey_link(row["customer_id"]))

    message = EmailMessage()
    message["From"] = f"{settings.sender_name} <{settings.sender_email}>"
    message["To"] = row["email"]
    message["Subject"] = f"Quick renewal survey for your {row['policy']}"
    message.set_content(body)
    return message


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
        return configured_url
    return f"http://{get_local_ip()}:{SURVEY_PORT}"


def is_private_survey_url(base_url: str) -> bool:
    host = urlparse(base_url).hostname or ""
    return host in PRIVATE_HOSTS or host.startswith(PRIVATE_PREFIXES)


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
    return f"{get_survey_base_url()}/survey.html?customer_id={customer_id}"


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
        print(message.get_content().strip())


def main() -> None:
    all_recipients = load_all_recipients()

    if "--preview" in os.sys.argv:
        preview_survey_mails(all_recipients)
        print("=" * 72)
        print(f"Company dashboard: {get_company_dashboard_url()}")
        return

    assert_public_survey_url_for_real_mail()

    if local_survey_server_required(all_recipients):
        ensure_local_survey_server_running()

    if not all_recipients:
        print("No recipients found in the dataset.")
        return

    settings = load_mail_settings()
    sent_count = send_survey_mails(all_recipients, settings)
    print(f"Done. Sent {sent_count} survey mail(s) to all recipients.")
    print("When customers submit the survey, agents will automatically predict churn and send return mails.")
    print(f"Company dashboard: {get_company_dashboard_url()}")
    print("Keep this terminal open. Press Ctrl+C only after survey testing is finished.")


if __name__ == "__main__":
    main()

"""Start the local survey web server."""

from __future__ import annotations

import csv
import http.server
import json
import os
import sys
import socketserver
import webbrowser
from pathlib import Path
from email.message import EmailMessage
from urllib.parse import urlparse

from insurance_retention_system import CustomerDetails, SurveyResponse, run_retention_workflow
from send_survey_mails import MailSettings, load_mail_settings


PORT = int(os.getenv("PORT", "800"))
HOST = "0.0.0.0"
PROJECT_DIR = Path(__file__).resolve().parent
CUSTOMER_DATASET_PATH = PROJECT_DIR / "survey_mail_dataset.csv"
RESPONSE_DATASET_PATH = PROJECT_DIR / "survey_responses.csv"
PREDICTION_DATASET_PATH = PROJECT_DIR / "churn_predictions.csv"


class ReusableTCPServer(socketserver.TCPServer):
    allow_reuse_address = True


class SurveyRequestHandler(http.server.SimpleHTTPRequestHandler):
    def do_POST(self) -> None:
        if self.path != "/submit_survey":
            self.send_error(404, "Not found")
            return

        content_length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(content_length).decode("utf-8")
        payload = json.loads(raw_body)

        result = handle_survey_submission(payload)
        body = json.dumps(result).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path in {"/dashboard", "/company_dashboard"}:
            self.path = "/company_dashboard.html"
            super().do_GET()
            return
        if parsed.path == "/churn_data":
            self._send_churn_data()
            return
        super().do_GET()

    def _send_churn_data(self) -> None:
        body = json.dumps({"predictions": load_csv_rows(PREDICTION_DATASET_PATH)})
        encoded = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)


def handle_survey_submission(payload: dict[str, str]) -> dict[str, object]:
    customer_id = payload["customer_id"]
    customer_lookup = load_customer_lookup()
    customer_row = customer_lookup.get(customer_id)
    if not customer_row:
        return {
            "ok": False,
            "message": f"No customer found for customer_id={customer_id}",
        }

    response_row = {
        "customer_id": customer_id,
        "rating": str(payload["rating"]),
        "intent": payload["intent"],
        "feedback_text": payload["feedback_text"],
        "processed": "true",
    }
    append_csv_row(
        RESPONSE_DATASET_PATH,
        ["customer_id", "rating", "intent", "feedback_text", "processed"],
        response_row,
    )

    customer = CustomerDetails(
        name=customer_row["name"],
        policy=customer_row["policy"],
        premium=float(customer_row["premium"]),
        expiry=customer_row["expiry"],
    )
    response = SurveyResponse(
        rating=int(response_row["rating"]),
        intent=response_row["intent"],
        feedback_text=response_row["feedback_text"],
    )
    evaluation = run_retention_workflow(customer, response)
    email_sent, email_error = send_automatic_retention_mail(customer_row, evaluation)

    append_csv_row(
        PREDICTION_DATASET_PATH,
        [
            "customer_id",
            "name",
            "email",
            "policy",
            "intent",
            "sentiment",
            "risk_level",
            "recommendation",
            "email_sent",
            "email_error",
        ],
        {
            "customer_id": customer_id,
            "name": customer_row["name"],
            "email": customer_row["email"],
            "policy": customer_row["policy"],
            "intent": evaluation["intent"],
            "sentiment": evaluation["sentiment"],
            "risk_level": evaluation["risk_level"],
            "recommendation": evaluation["recommendation"],
            "email_sent": str(email_sent).lower(),
            "email_error": email_error,
        },
    )
    mark_customer_responded(customer_id)

    return {
        "ok": True,
        "message": "Survey submitted. Agents evaluated churn and generated follow-up action.",
        "evaluation": evaluation,
        "email_sent": email_sent,
        "email_error": email_error,
        "dashboard_url": "/company_dashboard",
    }


def send_automatic_retention_mail(
    customer_row: dict[str, str],
    evaluation: dict[str, str],
) -> tuple[bool, str]:
    try:
        settings = load_mail_settings()
    except RuntimeError as error:
        return False, str(error)

    try:
        import smtplib

        message = build_retention_email(customer_row, evaluation, settings)
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as smtp:
            smtp.starttls()
            smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(message)
        return True, ""
    except Exception as error:
        return False, str(error)


def build_retention_email(
    customer_row: dict[str, str],
    evaluation: dict[str, str],
    settings: MailSettings,
) -> EmailMessage:
    message = EmailMessage()
    message["From"] = f"{settings.sender_name} <{settings.sender_email}>"
    message["To"] = customer_row["email"]
    message["Subject"] = f"Renewal support for your {customer_row['policy']}"
    message.set_content(evaluation["customer_message"])
    return message


def load_csv_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as csv_file:
        return list(csv.DictReader(csv_file))


def load_customer_lookup() -> dict[str, dict[str, str]]:
    return {row["customer_id"]: row for row in load_csv_rows(CUSTOMER_DATASET_PATH)}


def append_csv_row(path: Path, fieldnames: list[str], row: dict[str, str]) -> None:
    path_exists = path.exists() and path.stat().st_size > 0
    with path.open("a", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        if not path_exists:
            writer.writeheader()
        writer.writerow(row)


def mark_customer_responded(customer_id: str) -> None:
    rows = load_csv_rows(CUSTOMER_DATASET_PATH)
    if not rows:
        return
    fieldnames = list(rows[0].keys())
    for row in rows:
        if row["customer_id"] == customer_id:
            row["has_responded"] = "true"
    with CUSTOMER_DATASET_PATH.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def run_server(open_browser: bool = True) -> None:
    handler = SurveyRequestHandler
    survey_url = f"http://{get_local_ip()}:{PORT}/survey.html?customer_id=CUST001"
    try:
        with ReusableTCPServer((HOST, PORT), handler) as server:
            print(f"Survey server running at {survey_url}")
            print("Keep this window open while using survey links.")
            if open_browser:
                webbrowser.open(survey_url)
            server.serve_forever()
    except OSError as error:
        print(f"Could not start survey server on {HOST}:{PORT}.")
        print(f"Reason: {error}")
        print("Close any program using port 800, then run this script again.")


def get_local_ip() -> str:
    import socket

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def main() -> None:
    run_server(open_browser="--no-browser" not in sys.argv)


if __name__ == "__main__":
    import os

    os.chdir(PROJECT_DIR)
    main()

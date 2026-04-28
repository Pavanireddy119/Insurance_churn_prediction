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
from urllib.parse import unquote, urlparse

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

        status_code = 200
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(content_length).decode("utf-8")
            payload = json.loads(raw_body)
            result = handle_survey_submission(payload)
            if not result.get("ok", False):
                status_code = 400
        except Exception as error:
            result = {
                "ok": False,
                "message": f"Survey submission failed: {error}",
            }
            status_code = 500

        body = json.dumps(result).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path.startswith("/survey/") and len(parsed.path) > len("/survey/"):
            customer_id = unquote(parsed.path[len("/survey/") :])
            if not customer_id:
                self.send_error(400, "Missing customer id")
                return
            self.path = "/survey.html"
            super().do_GET()
            return
        if parsed.path in {"/", ""}:
            self.path = "/company_dashboard.html"
            super().do_GET()
            return
        if parsed.path in {"/dashboard", "/company_dashboard"}:
            self.path = "/company_dashboard.html"
            super().do_GET()
            return
        if parsed.path == "/churn_data":
            self._send_churn_data()
            return
        super().do_GET()

    def _send_churn_data(self) -> None:
        rows = load_csv_rows(PREDICTION_DATASET_PATH)
        body = json.dumps({"predictions": dedupe_rows_by_customer(rows)})
        encoded = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)


def handle_survey_submission(payload: dict[str, str]) -> dict[str, object]:
    customer_id = str(payload.get("customer_id", "")).strip()
    if not customer_id:
        return {
            "ok": False,
            "message": "customer_id is required in survey submission.",
        }
    customer_lookup = load_customer_lookup()
    customer_row = customer_lookup.get(customer_id)
    if not customer_row:
        return {
            "ok": False,
            "message": f"No customer found for customer_id={customer_id}",
        }

    response_row = {
        "customer_id": customer_id,
        "rating": str(payload.get("rating", "")).strip(),
        "intent": str(payload.get("intent", "")).strip(),
        "feedback_text": str(payload.get("feedback_text", "")).strip(),
        "processed": "true",
    }
    if not response_row["rating"] or not response_row["intent"] or not response_row["feedback_text"]:
        return {
            "ok": False,
            "message": "rating, intent, and feedback_text are required.",
        }
    upsert_csv_row(
        RESPONSE_DATASET_PATH,
        ["customer_id", "rating", "intent", "feedback_text", "processed"],
        response_row,
        key_field="customer_id",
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
    workflow_warning = ""
    try:
        evaluation = run_retention_workflow(customer, response)
    except Exception as error:
        workflow_warning = str(error)
        print(f"[WORKFLOW ERROR] {workflow_warning}")  # Log to console for debugging
        evaluation = build_fallback_evaluation(customer, response)
    email_sent, email_error = send_automatic_retention_mail(customer_row, evaluation)

    upsert_csv_row(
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
        key_field="customer_id",
    )
    mark_customer_responded(customer_id)

    return {
        "ok": True,
        "message": "Survey submitted. Agents evaluated churn and generated follow-up action.",
        "evaluation": evaluation,
        "email_sent": email_sent,
        "email_error": email_error,
        "workflow_warning": workflow_warning,
        "dashboard_url": "/company_dashboard",
    }


def build_fallback_evaluation(customer: CustomerDetails, response: SurveyResponse) -> dict[str, str]:
    intent = normalize_intent(response.intent)
    sentiment = classify_sentiment(response.rating, response.feedback_text)
    risk_level = classify_risk(intent, sentiment, response.rating)
    issues = identify_feedback_issues(response.feedback_text)
    recommendation = recommend_action(risk_level, issues, response.rating)
    
    # Generate customer message based on the specific recommendation
    customer_message = generate_customer_message(
        customer,
        risk_level,
        recommendation,
        response.feedback_text,
        response.rating,
        issues,
    )
    
    internal_alert = (
        f"Customer: {customer.name} | Risk: {risk_level} | Intent: {intent} | "
        f"Sentiment: {sentiment} | Action: {recommendation}"
    )
    return {
        "intent": intent,
        "sentiment": sentiment,
        "risk_level": risk_level,
        "recommendation": recommendation,
        "customer_message": customer_message,
        "internal_alert": internal_alert,
    }


def generate_customer_message(
    customer: CustomerDetails,
    risk_level: str,
    recommendation: str,
    feedback_text: str,
    rating: int,
    issues: set[str],
) -> str:
    """Generate a personalized customer message based on risk level and recommendation."""
    if risk_level == "HIGH RISK":
        if "price" in issues:
            return (
                f"Hi {customer.name},\n\n"
                f"Thank you for your feedback regarding your {customer.policy}. "
                f"We understand that pricing is important to you. We'd like to help!\n\n"
                f"Based on your rating of {rating}/5, we're offering you an exclusive 25% renewal discount on your policy. "
                f"Additionally, one of our senior advisors will reach out within 24 hours to discuss "
                f"how we can better meet your needs.\n\n"
                f"Your policy expires on {customer.expiry}. Please don't hesitate to renew soon "
                f"to maintain continuous coverage.\n\n"
                f"Best regards,\nThe Insurance Team"
            )
        elif "claims" in issues:
            return (
                f"Hi {customer.name},\n\n"
                f"Thank you for telling us about your claims concern with your {customer.policy}. "
                f"We're sorry this experience did not meet your expectations.\n\n"
                f"Based on your rating of {rating}/5, we're assigning claim escalation support, waiving the processing fee, "
                f"and adding a 15% renewal discount. A claims specialist will contact you shortly.\n\n"
                f"Your policy expires on {customer.expiry}. We'll help resolve the issue before you make your renewal decision.\n\n"
                f"Best regards,\nThe Insurance Team"
            )
        elif "service" in issues:
            return (
                f"Hi {customer.name},\n\n"
                f"Thank you for bringing your concerns to our attention. We take service quality seriously.\n\n"
                f"Based on your rating of {rating}/5, we're arranging a priority support callback, adding our Service Assurance "
                f"program, and offering a 15% renewal discount.\n\n"
                f"Your policy expires on {customer.expiry}. A specialist will contact you shortly to resolve your concerns "
                f"and discuss your renewal options.\n\n"
                f"Best regards,\nThe Insurance Team"
            )
        elif "coverage" in issues:
            return (
                f"Hi {customer.name},\n\n"
                f"Thank you for sharing your coverage feedback on your {customer.policy}.\n\n"
                f"Based on your rating of {rating}/5, we're offering a free coverage review, add-on consultation, "
                f"and a 12% renewal discount.\n\n"
                f"Your policy expires on {customer.expiry}. A specialist will help you compare your options before renewal.\n\n"
                f"Best regards,\nThe Insurance Team"
            )
        else:
            return (
                f"Hi {customer.name},\n\n"
                f"We value you as our customer and want to make sure we're meeting your expectations. "
                f"Your feedback is important to us.\n\n"
                f"Our retention specialist would like to have an urgent conversation with you about your {customer.policy} "
                f"and discuss tailored benefits that best suit your needs. Based on your rating of {rating}/5, "
                f"we're also offering a 10% renewal incentive "
                f"for your loyalty.\n\n"
                f"Your policy expires on {customer.expiry}. We'll reach out to you soon to schedule a call at your convenience.\n\n"
                f"Best regards,\nThe Insurance Team"
            )
    
    elif risk_level == "MEDIUM RISK":
        return (
            f"Hi {customer.name},\n\n"
            f"Thank you for responding to our survey. We appreciate your feedback on your {customer.policy}.\n\n"
            f"As a valued customer, we'd like to remind you that your policy expires on {customer.expiry}. "
            f"This is a great time to review your coverage and renew with us.\n\n"
            f"Because you rated us {rating}/5, we're including this loyalty offer: {recommendation}. "
            f"Renewing is easy - just visit our renewal portal or let us know if you have any questions.\n\n"
            f"Best regards,\nThe Insurance Team"
        )
    
    else:  # LOW RISK
        return (
            f"Hi {customer.name},\n\n"
            f"Thank you so much for your positive feedback about your {customer.policy}! "
            f"We're thrilled you rated us {rating}/5.\n\n"
            f"Your policy expires on {customer.expiry}. When it's time to renew, you can do so quickly and easily "
            f"through our digital renewal link - no need to wait on the phone.\n\n"
            f"We look forward to continuing to serve you. Thank you for being a valued customer!\n\n"
            f"Best regards,\nThe Insurance Team"
        )


def normalize_intent(raw_intent: str) -> str:
    cleaned = str(raw_intent).strip().lower()
    if cleaned in {"renew", "yes", "want to renew"}:
        return "renew"
    if cleaned in {"unsure", "not sure", "maybe"}:
        return "unsure"
    return "not renew"


def classify_sentiment(rating: int, feedback_text: str) -> str:
    text = feedback_text.lower()
    negative_words = ("issue", "delay", "bad", "expensive", "high", "complaint", "poor", "claim", "service")
    positive_words = ("good", "great", "excellent", "happy", "satisfied", "best")
    if rating <= 2 or any(word in text for word in negative_words):
        return "negative"
    if rating >= 4 and any(word in text for word in positive_words):
        return "positive"
    return "neutral"


def identify_feedback_issues(feedback_text: str) -> set[str]:
    lowered = feedback_text.lower()
    issues: set[str] = set()
    if any(word in lowered for word in ("price", "expensive", "premium", "cost", "costly", "afford")):
        issues.add("price")
    if any(word in lowered for word in ("claim", "settlement", "reimbursement", "approval", "delay", "delayed")):
        issues.add("claims")
    if any(word in lowered for word in ("service", "support", "agent", "response", "staff", "callback")):
        issues.add("service")
    if any(word in lowered for word in ("coverage", "covered", "benefit", "limit", "add-on", "addon")):
        issues.add("coverage")
    return issues


def classify_risk(intent: str, sentiment: str, rating: int) -> str:
    if intent == "not renew" or sentiment == "negative" or rating <= 2:
        return "HIGH RISK"
    if intent == "unsure" or sentiment == "neutral" or rating == 3:
        return "MEDIUM RISK"
    return "LOW RISK"


def recommend_action(risk_level: str, issues: set[str], rating: int) -> str:
    if risk_level == "HIGH RISK":
        if "price" in issues:
            return "Offer a strong renewal discount and connect with a senior advisor."
        if "claims" in issues:
            return "Offer a renewal discount and fast claims support."
        if "service" in issues:
            return "Offer a renewal discount and priority service restoration."
        if "coverage" in issues:
            return "Offer a renewal discount plus a tailored coverage review."
        return "Offer a renewal discount with urgent retention support."
    if risk_level == "MEDIUM RISK":
        if "price" in issues:
            return "Offer loyalty review options and special renewal offers."
        if issues.intersection({"claims", "service"}):
            return "Offer targeted support options and service improvement offers."
        if "coverage" in issues:
            return "Offer a coverage review plus additional renewal offers."
        return "Offer renewal options and loyalty offers to keep the policy."
    if risk_level == "LOW RISK":
        return "Explain the renewal process and provide the digital renewal link."
    return "Explain the renewal process and provide the digital renewal link."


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


def dedupe_rows_by_customer(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """Keep only the latest row per customer while preserving newest-first write order."""
    by_customer: dict[str, dict[str, str]] = {}
    for row in rows:
        customer_id = str(row.get("customer_id", "")).strip()
        if customer_id:
            by_customer[customer_id] = row
    return list(by_customer.values())


def load_customer_lookup() -> dict[str, dict[str, str]]:
    return {row["customer_id"]: row for row in load_csv_rows(CUSTOMER_DATASET_PATH)}


def append_csv_row(path: Path, fieldnames: list[str], row: dict[str, str]) -> None:
    path_exists = path.exists() and path.stat().st_size > 0
    with path.open("a", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        if not path_exists:
            writer.writeheader()
        writer.writerow(row)


def upsert_csv_row(path: Path, fieldnames: list[str], row: dict[str, str], key_field: str) -> None:
    rows = load_csv_rows(path)
    key_value = str(row.get(key_field, "")).strip()
    updated = False

    for index, existing in enumerate(rows):
        if str(existing.get(key_field, "")).strip() == key_value:
            rows[index] = row
            updated = True
            break

    if not updated:
        rows.append(row)

    with path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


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
    survey_url = f"http://{get_local_ip()}:{PORT}/survey/CUST001"
    try:
        with ReusableTCPServer((HOST, PORT), handler) as server:
            print(f"Survey server running at {survey_url}")
            print("Keep this window open while using survey links.")
            if open_browser:
                webbrowser.open(survey_url)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                print("\nSurvey server stopped by user.")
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

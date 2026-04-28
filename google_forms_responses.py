"""Collect survey responses from Google Sheets and process them through the agent system."""

from __future__ import annotations

import csv
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from insurance_retention_system import (
    CustomerDetails,
    SurveyResponse,
    run_retention_workflow,
)


RESPONSE_DATASET_PATH = Path("survey_responses.csv")


@dataclass
class GoogleFormResponse:
    """Represents a single Google Form response."""
    timestamp: str
    customer_id: str
    satisfaction_rating: int
    renewal_intent: str
    feedback_text: str


def load_responses_from_csv(csv_path: Path) -> list[GoogleFormResponse]:
    """Load Google Form responses from CSV export.
    
    Google Forms automatically creates a Google Sheet with responses.
    Download this sheet as CSV and pass the path here.
    
    Expected CSV columns:
    - Timestamp
    - Customer ID (or similar field name)
    - How satisfied are you with your vehicle insurance? (or your rating question)
    - Do you plan to renew? (or your intent question)
    - Tell us the main reason for your choice (or your feedback question)
    
    Args:
        csv_path: Path to the exported Google Forms CSV file
        
    Returns:
        List of GoogleFormResponse objects
    """
    responses: list[GoogleFormResponse] = []
    
    with csv_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Find the columns dynamically (Google Forms creates them based on question text)
            # You may need to adjust these field names based on your actual Google Form
            
            # Try to find customer ID column
            customer_id = None
            for key in row.keys():
                if "customer" in key.lower() and "id" in key.lower():
                    customer_id = row[key].strip()
                    break
            
            if not customer_id:
                print(f"Warning: Skipping row with no customer ID: {row}")
                continue
            
            # Try to find satisfaction rating
            rating = 3  # default
            for key in row.keys():
                if "satisfied" in key.lower() or "rating" in key.lower():
                    try:
                        # Extract the first number from the response
                        rating_str = row[key].strip().split()[0]
                        rating = int(rating_str)
                        if rating not in range(1, 6):
                            rating = 3
                    except (ValueError, IndexError):
                        rating = 3
                    break
            
            # Try to find renewal intent
            intent = "unsure"  # default
            for key in row.keys():
                if "renew" in key.lower() or "intent" in key.lower():
                    value = row[key].strip().lower()
                    if "yes" in value or "renew" in value:
                        intent = "renew"
                    elif "no" in value or "not renew" in value:
                        intent = "not renew"
                    elif "unsure" in value or "unclear" in value:
                        intent = "unsure"
                    break
            
            # Try to find feedback
            feedback = ""
            for key in row.keys():
                if "reason" in key.lower() or "feedback" in key.lower() or "comment" in key.lower():
                    feedback = row[key].strip()
                    break
            
            timestamp = row.get("Timestamp", "")
            
            response = GoogleFormResponse(
                timestamp=timestamp,
                customer_id=customer_id,
                satisfaction_rating=rating,
                renewal_intent=intent,
                feedback_text=feedback,
            )
            responses.append(response)
    
    return responses


def process_google_form_responses(
    csv_path: Path,
    customer_dataset_path: Path = Path("survey_mail_dataset.csv"),
    output_csv_path: Path = RESPONSE_DATASET_PATH,
) -> None:
    """Process Google Form responses and run them through the agent system.
    
    This function:
    1. Loads Google Form responses from CSV
    2. Matches them with customer data
    3. Runs them through the retention agent system
    4. Saves results to survey_responses.csv
    5. Sends personalized return emails
    
    Args:
        csv_path: Path to downloaded Google Forms responses CSV
        customer_dataset_path: Path to customer dataset
        output_csv_path: Path where results will be saved
    """
    # Load responses from Google Forms
    print(f"Loading responses from {csv_path}...")
    responses = load_responses_from_csv(csv_path)
    print(f"Loaded {len(responses)} responses from Google Forms")
    
    # Load customer data
    print(f"Loading customer data from {customer_dataset_path}...")
    customers: dict[str, dict] = {}
    with customer_dataset_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            customers[row["customer_id"]] = row
    
    # Process each response
    results = []
    processed_count = 0
    failed_count = 0
    
    for response in responses:
        customer_data = customers.get(response.customer_id)
        if not customer_data:
            print(f"Warning: Customer {response.customer_id} not found in database")
            failed_count += 1
            continue
        
        try:
            customer = CustomerDetails(
                name=customer_data["name"],
                policy=customer_data["policy"],
                premium=float(customer_data["premium"]),
                expiry=customer_data["expiry"],
            )
            
            survey_response = SurveyResponse(
                rating=response.satisfaction_rating,
                intent=response.renewal_intent,
                feedback_text=response.feedback_text,
            )
            
            # Run through agent system
            result = run_retention_workflow(customer, survey_response)
            
            results.append({
                "timestamp": response.timestamp,
                "customer_id": response.customer_id,
                "name": customer.name,
                "email": customer_data["email"],
                "rating": response.satisfaction_rating,
                "intent": response.renewal_intent,
                "feedback": response.feedback_text,
                "risk_level": result.get("risk_level", ""),
                "recommendation": result.get("recommendation", ""),
                "processed": True,
            })
            processed_count += 1
            print(f"Processed: {customer.name} - Risk: {result.get('risk_level', 'unknown')}")
            
        except Exception as e:
            print(f"Error processing {response.customer_id}: {e}")
            failed_count += 1
    
    # Save results
    if results:
        print(f"\nSaving {len(results)} processed responses to {output_csv_path}...")
        with output_csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=results[0].keys())
            writer.writeheader()
            writer.writerows(results)
    
    print(f"\n{'=' * 72}")
    print(f"Processing complete!")
    print(f"Successfully processed: {processed_count}")
    print(f"Failed/skipped: {failed_count}")
    print(f"Results saved to: {output_csv_path}")


def main() -> None:
    """Main entry point for processing Google Form responses."""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python google_forms_responses.py <path_to_exported_csv>")
        print("\nExample:")
        print("  python google_forms_responses.py downloads/Form\\ Responses\\ 1.csv")
        print("\nSteps:")
        print("1. Open your Google Form")
        print("2. Click the 'Responses' tab")
        print("3. Click the Google Sheets icon to create a linked sheet")
        print("4. Download the sheet as CSV (File > Download > CSV)")
        print("5. Run this script with the downloaded CSV file")
        return
    
    csv_path = Path(sys.argv[1])
    
    if not csv_path.exists():
        print(f"Error: File not found: {csv_path}")
        return
    
    process_google_form_responses(csv_path)


if __name__ == "__main__":
    main()

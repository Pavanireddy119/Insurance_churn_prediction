# Google Forms Integration Guide

This guide explains how to set up and use Google Forms for your insurance survey system.

## Overview

Instead of a local survey server, you'll use Google Forms to:
- ✅ Collect survey responses securely
- ✅ Auto-save responses to Google Sheets
- ✅ Access responses from anywhere
- ✅ No server maintenance needed
- ✅ Better mobile experience 

## Quick Start (5 minutes)

### 1. Create Google Form
```
https://forms.google.com → Create new form
```

### 2. Add Form Questions
See **GOOGLE_FORMS_SETUP.md** for exact field setup

### 3. Get Form URL
- Click "Send" button (top right)
- Copy the form link
- Add to `.env`:
```
GOOGLE_FORM_URL=https://forms.google.com/forms/d/YOUR_FORM_ID/viewform
```

### 4. Update Environment
Create/update `.env` file:
```env
# Gmail SMTP settings (for sending surveys)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SENDER_EMAIL=your-email@gmail.com
SENDER_NAME=Insurance Renewal Team

# Google Form settings
GOOGLE_FORM_URL=https://forms.google.com/forms/d/YOUR_FORM_ID/viewform
```

### 5. Send Surveys
```bash
python send_survey_mails.py
```

Emails will include the Google Form link!

## Detailed Workflow

### Step 1: Set Up Google Form

1. Go to https://forms.google.com
2. Click **"+ Create"** → **"Blank form"**
3. Title: **"Vehicle Insurance Renewal Survey"**

#### Add Questions:

**Question 1: Customer ID**
- Type: **Short answer**
- Title: "Customer ID"
- Required: ✓ (Check the box)

**Question 2: Satisfaction Rating**
- Type: **Multiple choice**
- Title: "How satisfied are you with your vehicle insurance?"
- Options:
  - 5 - Very satisfied
  - 4 - Satisfied
  - 3 - Neutral
  - 2 - Unsatisfied
  - 1 - Very unsatisfied
- Required: ✓

**Question 3: Renewal Intent**
- Type: **Multiple choice**
- Title: "Do you plan to renew?"
- Options:
  - Yes, I want to renew
  - I am unsure
  - No, I do not want to renew
- Required: ✓

**Question 4: Feedback**
- Type: **Paragraph**
- Title: "Tell us the main reason for your choice"
- Helper text: "Example: premium is high, claim delay, service issue, good coverage..."
- Required: ✓

### Step 2: Configure Form Distribution

**Option A: Manual Distribution (Simplest)**
1. In your form, click **"Send"** (top right)
2. Copy the link
3. Add to `.env` as `GOOGLE_FORM_URL`
4. Emails sent via `send_survey_mails.py` will include this link

**Option B: Pre-filled Customer ID (Advanced)**
To auto-fill customer ID for better UX:

1. Open the form in edit mode
2. Right-click on Customer ID field → Inspect (F12)
3. Find `data-fieldid="XXXXXXXXX"` - copy the ID
4. Update `.env`:
```env
GOOGLE_FORM_URL=https://forms.google.com/forms/d/FORM_ID/viewform?usp=pp_url&entry=FIELD_ID=
```

Then `send_survey_mails.py` will auto-append the customer ID!

### Step 3: Collect Responses

Responses automatically appear in an attached Google Sheet:

1. Open your form
2. Click **"Responses"** tab
3. Click the Google Sheets icon (↗️)
4. A new Google Sheet is created with all responses

### Step 4: Download & Process Responses

**Manual Process:**

1. Open the Google Sheet with responses
2. Click **"File"** → **"Download"** → **"CSV"**
3. Save to your project folder (e.g., `responses.csv`)

**Process with Python:**

```bash
python google_forms_responses.py "path/to/responses.csv"
```

This will:
- Parse Google Form responses
- Match with customer database
- Run through agent system (sentiment, intent, churn prediction)
- Send personalized follow-up emails
- Save results to `survey_responses.csv`

### Step 5: Run Full Workflow

```bash
# 1. Send survey emails (with Google Form link)
python send_survey_mails.py

# 2. Wait for responses (check form responses online)

# 3. Download responses as CSV

# 4. Process responses
python google_forms_responses.py "path/to/downloaded_csv.csv"
```

## Environment Setup

### For Gmail (Recommended)

1. Use **Gmail App Passwords** (not your regular password):
   - Go to https://myaccount.google.com/apppasswords
   - Select "Mail" and "Windows Computer"
   - Copy the 16-character password

2. Update `.env`:
```env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=abcd efgh ijkl mnop
SENDER_EMAIL=your-email@gmail.com
```

### For Other Email Providers

Update SMTP settings accordingly (Outlook, SendGrid, etc.)

## Complete .env Example

```env
# Email Configuration
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-16-char-app-password
SENDER_EMAIL=your-email@gmail.com
SENDER_NAME=Insurance Renewal Team

# Google Form Configuration
GOOGLE_FORM_URL=https://forms.google.com/forms/d/1ABC2defGHIjk3LmnoPQRstUVwxyz456/viewform

# Optional: For pre-filling customer ID
# GOOGLE_FORM_CUSTOMER_ID_ENTRY=123456789
```

## Testing

### Preview Emails
```bash
python send_survey_mails.py --preview
```

Shows sample email that will be sent.

### Test Email Send
Edit `survey_mail_dataset.csv` and add a test row with your own email:
```
name,email,customer_id,policy,premium,expiry
Test User,your-email@gmail.com,TEST001,Basic,500,2025-05-01
```

Run:
```bash
python send_survey_mails.py
```

You should receive the email within a minute.

## Troubleshooting

### "GOOGLE_FORM_URL not configured"
- Check `.env` file exists in project root
- Ensure `GOOGLE_FORM_URL` line is not commented out
- Form URL should start with `https://forms.google.com/`

### Emails not sending
- Check Gmail App Password is exactly 16 characters
- Ensure `.env` file format is correct (no quotes around values)
- For Gmail: Check "Less secure apps" may need to be enabled

### Form responses not parsing
- Download CSV and check column names
- Column names must match form questions
- Run: `python google_forms_responses.py` with wrong path to see error

### Form link in emails doesn't match
- Make sure `GOOGLE_FORM_URL` matches what you copied
- Check no typos in URL

## Architecture

```
Customer Database (survey_mail_dataset.csv)
        ↓
   [Send Emails] ← Reads from CSV
        ↓
   Email with Google Form Link
        ↓
   Customer fills Google Form
        ↓
   Responses auto-saved in Google Sheet
        ↓
   [Download CSV] ← User downloads responses
        ↓
   [Process Responses] ← Runs python script
        ↓
   Agent System (Sentiment, Intent, Churn Prediction)
        ↓
   Send Personalized Return Emails
        ↓
   Results saved to survey_responses.csv
```

## Advanced: Google Sheets API Integration

For fully automated response collection (no manual download needed):

1. Set up Google Sheets API credentials
2. Use `google_forms_responses.py` to fetch responses automatically
3. Could be triggered daily via cron/scheduled task

(Implementation available upon request)

## File Reference

- `GOOGLE_FORMS_SETUP.md` - Form creation steps
- `send_survey_mails.py` - Updated to support Google Forms
- `google_forms_responses.py` - Process responses script
- `.env` - Configuration file (create if doesn't exist)

## Support

For Google Forms help: https://support.google.com/forms
For Gmail app passwords: https://support.google.com/accounts/answer/185833

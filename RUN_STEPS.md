# Step-by-Step: Running Google Forms Survey System

## Prerequisites Checklist

Before starting, make sure you have:

- [ ] Python 3.8+ installed
- [ ] Gmail account (or other email provider)
- [ ] Google account (for creating the form)
- [ ] Customer data in `survey_mail_dataset.csv`
- [ ] Internet connection

---

## Phase 1: Setup (One-time)

### Step 1.1: Create Google Form

1. Open https://forms.google.com in browser
2. Click **"+ Create"** → **"Blank form"**
3. Title it: **"Vehicle Insurance Renewal Survey"**
4. Add 4 questions:

   **Q1: Customer ID**
   - Type: Short answer
   - Required: ✓
   
   **Q2: How satisfied are you with your vehicle insurance?**
   - Type: Multiple choice
   - Options: 5 - Very satisfied, 4 - Satisfied, 3 - Neutral, 2 - Unsatisfied, 1 - Very unsatisfied
   - Required: ✓
   
   **Q3: Do you plan to renew?**
   - Type: Multiple choice
   - Options: Yes, I want to renew | I am unsure | No, I do not want to renew
   - Required: ✓
   
   **Q4: Tell us the main reason for your choice**
   - Type: Paragraph
   - Required: ✓

5. Click **"Send"** button → Copy the form URL
   - It looks like: `https://forms.google.com/forms/d/FORM_ID/viewform`

### Step 1.2: Set Up Email Configuration

**For Gmail (Recommended):**

1. Go to https://myaccount.google.com/apppasswords
2. Select "Mail" and "Windows Computer"
3. Copy the 16-character app password
4. Create file `.env` in project root:
   ```env
   SMTP_HOST=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USER=your-email@gmail.com
   SMTP_PASSWORD=paste-16-char-password-here
   SENDER_EMAIL=your-email@gmail.com
   SENDER_NAME=Insurance Renewal Team
   GOOGLE_FORM_URL=https://forms.google.com/forms/d/YOUR_FORM_ID/viewform
   ```

**For Other Email Providers:**
- Outlook: `smtp.office365.com:587`
- SendGrid: `smtp.sendgrid.net:587`
- (Use their SMTP settings)

### Step 1.3: Check Customer Data

Make sure `survey_mail_dataset.csv` exists with columns:
```
name,email,customer_id,policy,premium,expiry,has_responded
John Doe,john@example.com,CUST001,Basic,500,2025-05-01,false
Jane Smith,jane@example.com,CUST002,Premium,800,2025-06-15,false
```

---

## Phase 2: Testing (5 minutes)

### Step 2.1: Test Email Configuration

```bash
# Preview the emails that will be sent
python send_survey_mails.py --preview
```

**Expected Output:**
- Shows sample emails with Google Form link
- Displays the form URL
- Lists form fields

**If it fails:** Check `.env` file formatting (no quotes around values)

### Step 2.2: Create Test Customer

Edit `survey_mail_dataset.csv` and add your own email:
```
Your Name,your-email@gmail.com,TEST001,Basic,500,2025-05-01,false
```

### Step 2.3: Send Test Email

```bash
python send_survey_mails.py
```

**Expected Output:**
```
Sent survey mail to Your Name <your-email@gmail.com>
Done. Sent 1 survey mail(s) to all recipients.
Responses will be collected in your Google Form.
```

**Check your email** - You should receive the survey email within 1 minute with a link to the Google Form.

### Step 2.4: Test Google Form

1. Click the link in your test email
2. Fill out the survey:
   - Customer ID: `TEST001`
   - Satisfaction: Select any option
   - Renewal: Select any option
   - Reason: Type any feedback
3. Click **"Submit"**
4. You should see a success message

---

## Phase 3: Collect Live Responses

### Step 3.1: Prepare Your Customer List

Edit `survey_mail_dataset.csv` with your real customer data:
```csv
name,email,customer_id,policy,premium,expiry,has_responded
John Doe,john@example.com,CUST001,Basic,500,2025-05-01,false
Jane Smith,jane@example.com,CUST002,Premium,800,2025-06-15,false
Bob Johnson,bob@example.com,CUST003,Standard,600,2025-04-30,false
```

### Step 3.2: Send Surveys to All Customers

```bash
python send_survey_mails.py
```

**What happens:**
- Sends email to each customer with Google Form link
- Each email includes their unique customer ID
- Emails are sent one by one (slow enough to avoid spam filters)

**Expected Output:**
```
Sent survey mail to John Doe <john@example.com>
Sent survey mail to Jane Smith <jane@example.com>
Sent survey mail to Bob Johnson <bob@example.com>
Done. Sent 3 survey mail(s) to all recipients.
Responses will be collected in your Google Form.
```

### Step 3.3: Monitor Responses

1. Open your Google Form
2. Click **"Responses"** tab
3. Watch responses come in as customers submit
4. You'll see all responses in real-time

---

## Phase 4: Process Responses (When Ready)

### Step 4.1: Download Responses as CSV

1. Open your Google Form
2. Click **"Responses"** tab
3. Click the **Google Sheets icon** (↗️) - this creates a linked Google Sheet
4. Open the Google Sheet
5. Click **"File"** → **"Download"** → **"CSV"**
6. Save to your project folder (example: `responses.csv`)

### Step 4.2: Process Responses Through Agent System

```bash
python google_forms_responses.py "responses.csv"
```

**What happens:**
1. Reads Google Form responses from CSV
2. Matches customers with their data
3. Analyzes sentiment and intent
4. Predicts churn risk
5. Sends personalized follow-up emails
6. Saves results to `survey_responses.csv`

**Expected Output:**
```
Loading responses from responses.csv...
Loaded 3 responses from Google Forms
Loading customer data from survey_mail_dataset.csv...
Processed: John Doe - Risk: low
Processed: Jane Smith - Risk: medium
Processed: Bob Johnson - Risk: high

========================================================================
Processing complete!
Successfully processed: 3
Failed/skipped: 0
Results saved to: survey_responses.csv
```

### Step 4.3: Check Results

Open `survey_responses.csv` - contains:
```
customer_id,name,email,rating,intent,feedback,risk_level,recommendation,processed
CUST001,John Doe,john@example.com,5,renew,Good service,low,Send discount offer,true
CUST002,Jane Smith,jane@example.com,3,unsure,Premium too high,medium,Review pricing,true
```

---

## Complete Workflow Summary

```
┌─────────────────────────────────────────────────┐
│ 1. CREATE GOOGLE FORM (5 min)                    │
│    → Get form URL                                │
└──────────────────┬──────────────────────────────┘
                   ↓
┌──────────────────────────────────────────────────┐
│ 2. SETUP .env FILE (2 min)                       │
│    → GOOGLE_FORM_URL                             │
│    → SMTP_HOST, SMTP_USER, SMTP_PASSWORD         │
└──────────────────┬──────────────────────────────┘
                   ↓
┌──────────────────────────────────────────────────┐
│ 3. TEST EMAIL (3 min)                            │
│    $ python send_survey_mails.py --preview       │
│    $ python send_survey_mails.py  (add test row) │
│    → Check test email received                   │
└──────────────────┬──────────────────────────────┘
                   ↓
┌──────────────────────────────────────────────────┐
│ 4. SEND SURVEYS (varies)                         │
│    $ python send_survey_mails.py                 │
│    → Sends to all customers in CSV               │
└──────────────────┬──────────────────────────────┘
                   ↓
┌──────────────────────────────────────────────────┐
│ 5. WAIT FOR RESPONSES (varies)                   │
│    → Check Google Form Responses tab             │
│    → Download CSV when ready                     │
└──────────────────┬──────────────────────────────┘
                   ↓
┌──────────────────────────────────────────────────┐
│ 6. PROCESS RESPONSES (2 min)                     │
│    $ python google_forms_responses.py responses.csv
│    → Agent analysis                              │
│    → Send follow-up emails                       │
│    → Save results to survey_responses.csv        │
└──────────────────────────────────────────────────┘
```

---

## All Commands Reference

| Task | Command |
|------|---------|
| Preview emails | `python send_survey_mails.py --preview` |
| Send surveys | `python send_survey_mails.py` |
| Process responses | `python google_forms_responses.py "path/to/responses.csv"` |
| View dashboard | `python start_survey_server.py` |

---

## Troubleshooting

### Problem: "GOOGLE_FORM_URL not configured"
```
Solution:
1. Check .env file exists in project root
2. Verify line: GOOGLE_FORM_URL=https://forms.google.com/forms/d/...
3. No quotes around the URL
4. Restart terminal after saving .env
```

### Problem: Emails not sending
```
Solution:
1. For Gmail: Use App Password (not regular password)
   → https://myaccount.google.com/apppasswords
2. Check SMTP settings in .env:
   - SMTP_HOST=smtp.gmail.com
   - SMTP_PORT=587
3. Remove any spaces in SMTP_PASSWORD
```

### Problem: Can't find responses to process
```
Solution:
1. Make sure Google Form has responses
2. Go to Form → Responses tab
3. Click Google Sheets icon (↗️)
4. Download that sheet as CSV
5. Check file path in command:
   python google_forms_responses.py "path/to/file.csv"
```

### Problem: Form link in email is wrong
```
Solution:
1. Copy exact URL from Google Form
2. Click "Send" button in form
3. Copy the long link (not the short one)
4. Paste in .env as GOOGLE_FORM_URL
5. Make sure it starts with https://forms.google.com/forms/d/
```

### Problem: Python not found
```
Solution:
1. Check Python is installed: python --version
2. Should show Python 3.8 or higher
3. If not, download from python.org
```

---

## Quick Start (If you just want to test quickly)

```bash
# 1. Create .env with your settings
# 2. Add one test row to survey_mail_dataset.csv with your email
# 3. Run:
python send_survey_mails.py

# 4. Check your email
# 5. Fill out Google Form
# 6. Download responses CSV
# 7. Run:
python google_forms_responses.py "responses.csv"

# 8. Check survey_responses.csv for results
```

---

## Next Steps

1. ✅ Follow Step 1.1 - Create Google Form
2. ✅ Follow Step 1.2 - Setup .env file
3. ✅ Follow Step 2 - Test everything
4. ✅ Follow Step 3 - Send real surveys
5. ✅ Follow Step 4 - Process responses

**Questions?** Check the markdown files:
- `GOOGLE_FORMS_SETUP.md` - Form creation details
- `GOOGLE_FORMS_INTEGRATION_GUIDE.md` - Full integration info
- `GOOGLE_FORMS_QUICK_REFERENCE.md` - Quick lookup

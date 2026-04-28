# Google Forms Migration - Quick Reference

## What Changed?

| Before | After |
|--------|-------|
| Local HTML survey | Google Forms |
| Customers access via local server URL | Customers click link from email |
| Manual server management | Fully hosted by Google |
| Local port 800 required | No ports needed |
| Responses in local server | Auto-saved to Google Sheet |
| Manual response processing | One-click CSV download + processing |

## Quick Setup (3 Steps)

### 1️⃣ Create Google Form
- Go to https://forms.google.com
- See `GOOGLE_FORMS_SETUP.md` for exact fields
- Copy form URL

### 2️⃣ Update .env
```env
GOOGLE_FORM_URL=https://forms.google.com/forms/d/FORM_ID/viewform
```

### 3️⃣ Send Surveys
```bash
python send_survey_mails.py
```

## New Workflow

### Sending Surveys
```bash
# Same as before - but now sends Google Form link
python send_survey_mails.py
```

### Processing Responses (New)
```bash
# 1. Download responses CSV from Google Form
# 2. Run this command
python google_forms_responses.py "path/to/downloaded.csv"
```

## Files Modified

✏️ **send_survey_mails.py**
- Added Google Forms support
- No local server needed
- `is_using_google_forms()` - checks if Google Forms configured
- `get_google_form_url()` - gets form URL

📄 **New Files**
- `GOOGLE_FORMS_SETUP.md` - Step-by-step form creation
- `GOOGLE_FORMS_INTEGRATION_GUIDE.md` - Full integration guide
- `google_forms_responses.py` - Process responses from Google Forms

## Commands Reference

```bash
# Preview emails with Google Form links
python send_survey_mails.py --preview

# Send survey emails
python send_survey_mails.py

# Process downloaded Google Form responses
python google_forms_responses.py "path/to/responses.csv"

# View dashboard
python start_survey_server.py
```

## Key Environment Variables

```env
# Email sending
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SENDER_EMAIL=your-email@gmail.com

# Google Forms (NEW)
GOOGLE_FORM_URL=https://forms.google.com/forms/d/YOUR_ID/viewform
```

## Response Processing Flow

```
Google Form (Online)
    ↓
Google Sheet (Auto-collects responses)
    ↓
Download CSV
    ↓
python google_forms_responses.py "file.csv"
    ↓
Agent System (Analyzes sentiment, intent, churn risk)
    ↓
Sends personalized return emails
    ↓
Results in survey_responses.csv
```

## Features

✅ **No local server** - Full cloud-based  
✅ **Pre-filled customer ID** - (Optional) - better UX  
✅ **Mobile friendly** - Google Forms works perfectly on phones  
✅ **Spam protection** - Built-in  
✅ **Response tracking** - See responses in real-time  
✅ **Download data** - Export to CSV anytime  
✅ **Same agent system** - All analysis features work as before  

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "GOOGLE_FORM_URL not configured" | Add to .env file |
| Emails not sending | Check Gmail app password (16 chars) |
| Form link wrong in emails | Verify GOOGLE_FORM_URL in .env |
| Can't process responses | Make sure downloaded CSV has response data |

## Next Steps

1. ✅ Read `GOOGLE_FORMS_SETUP.md`
2. ✅ Create your Google Form
3. ✅ Get form URL & add to .env
4. ✅ Test: `python send_survey_mails.py --preview`
5. ✅ Send surveys: `python send_survey_mails.py`
6. ✅ Wait for responses in Google Form
7. ✅ Download responses CSV
8. ✅ Process: `python google_forms_responses.py "responses.csv"`

## Questions?

- Form setup help → `GOOGLE_FORMS_SETUP.md`
- Integration guide → `GOOGLE_FORMS_INTEGRATION_GUIDE.md`
- Google Forms help → https://support.google.com/forms
- Gmail app passwords → https://support.google.com/accounts/answer/185833

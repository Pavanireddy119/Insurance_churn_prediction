# Google Forms Integration Setup

## Step 1: Create a Google Form

1. Go to [Google Forms](https://forms.google.com)
2. Create a new form titled **"Vehicle Insurance Renewal Survey"**

## Step 2: Add Form Fields

Add the following questions to your Google Form:

### Question 1: Customer ID
- **Type:** Short answer
- **Question:** "Customer ID"
- **Required:** Yes
- **Description:** This will be pre-filled via URL parameters

### Question 2: Satisfaction Rating
- **Type:** Multiple choice
- **Question:** "How satisfied are you with your vehicle insurance?"
- **Required:** Yes
- **Options:**
  - 5 - Very satisfied
  - 4 - Satisfied
  - 3 - Neutral
  - 2 - Unsatisfied
  - 1 - Very unsatisfied

### Question 3: Renewal Intent
- **Type:** Multiple choice
- **Question:** "Do you plan to renew?"
- **Required:** Yes
- **Options:**
  - Yes, I want to renew
  - I am unsure
  - No, I do not want to renew

### Question 4: Feedback
- **Type:** Paragraph
- **Question:** "Tell us the main reason for your choice"
- **Required:** Yes
- **Placeholder:** "Example: premium is high, claim delay, service issue, good coverage..."

## Step 3: Get Your Form Link

1. Click **"Send"** button (top right)
2. Copy the **form link** (it looks like: `https://forms.google.com/forms/d/FORM_ID/viewform`)
3. Add this link to your `.env` file or configuration

## Step 4: Use Pre-filled Links (Optional)

To pre-fill the Customer ID in the form, append URL parameters:
```
https://forms.google.com/forms/d/FORM_ID/viewform?usp=pp_url&entry=FIELD_ID=CUSTOMER_ID
```

To find field IDs:
1. Open the form and inspect element (F12)
2. Look for `data-fieldid` or use Google Forms API

## Step 5: Setup Responses Collection

### Option A: Manual Collection
- Responses auto-collect in Google Sheets
- Download responses as CSV when needed

### Option B: Automated Collection (Google Sheets API)
- Set up Google Sheets API authentication
- Create a script to fetch responses automatically

### Option C: Google Forms REST API
- Use the Forms API to query responses programmatically

## Environment Variables to Add

Add to your `.env` file:
```
GOOGLE_FORM_URL=https://forms.google.com/forms/d/YOUR_FORM_ID/viewform
GOOGLE_FORM_EDIT_URL=https://forms.google.com/forms/d/YOUR_FORM_ID/edit
GOOGLE_SHEETS_ID=YOUR_RESPONSES_SHEET_ID
```

## Next Steps

1. Update `send_survey_mails.py` to use `GOOGLE_FORM_URL` instead of local server
2. No local survey server needed anymore
3. Responses will be collected in Google Sheets automatically

## Benefits
✅ No local server required  
✅ Responses auto-collected in Google Sheets  
✅ Works from any device/network  
✅ Better spam protection  
✅ No maintenance needed

# Public Survey Hosting Steps

Local links like `127.0.0.1`, `localhost`, `172.x.x.x`, and `192.168.x.x` will
not open for other people on the internet. They only work on your computer or
sometimes on the same private network.

## Fix

Deploy this project to a public host, then set `SURVEY_BASE_URL` in `.env`.

Example:

```env
SURVEY_BASE_URL=https://your-public-app-url
```

Then send fresh survey mails:

```powershell
python send_survey_mails.py
```

Old emails with `127.0.0.1` links will never work for other people. Send new
emails after setting the public URL.

## Render Deployment

This project includes `render.yaml`.

1. Push the project to GitHub.
2. Create a new Render web service from that GitHub repo.
3. Render will use:

```text
python start_survey_server.py --no-browser
```

4. Add environment variables in Render:

```env
OPENROUTER_ENABLED=true
OPENROUTER_API_KEY=your_openrouter_api_key
OPENROUTER_MODEL=meta-llama/llama-3.1-8b-instruct:free
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_app_password
SENDER_EMAIL=your_email@gmail.com
SENDER_NAME=Vehicle Insurance Renewal Team
SURVEY_BASE_URL=https://your-render-app.onrender.com
```

5. Copy the Render app URL into your local `.env` as `SURVEY_BASE_URL`.

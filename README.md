# H Photography website

A responsive photography portfolio and enquiry website built with Flask.

## Features

- Minimal black-and-white editorial design
- Responsive navigation and portfolio sections
- Three configurable photography packages
- Enquiry form with CSRF protection, server-side validation, a honeypot field and rate limiting
- Optional SMTP email delivery
- No database required for the starter version

## Run locally

1. Install Python 3.10 or newer.
2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   # macOS / Linux
   source .venv/bin/activate
   # Windows PowerShell
   .venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env`. Set a long random `SECRET_KEY`.
5. Set your SMTP details and business email in `.env` to enable form delivery.
6. Run:

   ```bash
   python app.py
   ```

7. Visit http://127.0.0.1:5000

Without SMTP configuration, the form validates submissions but cannot email them. The page displays a warning and provides the direct email link as a fallback.

## Add your photography

Place your images in `static/images/`. Then replace the placeholder `<div>` elements in `templates/index.html` with image elements, for example:

```html
<img src="{{ url_for('static', filename='images/your-photo.jpg') }}"
     alt="Describe the photograph">
```

Use images you own or have permission to publish. Compress images for fast loading and provide descriptive alt text.

## Before publishing

- Replace `YOUR_EMAIL@example.com` in `templates/index.html` with your real enquiry email.
- Replace the placeholder gallery blocks with your own work.
- Review package names and inclusions in `app.py`; add confirmed prices only when decided.
- Set a unique, random `SECRET_KEY`; never deploy with the development fallback.
- Use a production WSGI server such as Gunicorn behind HTTPS.
- Set `RATELIMIT_STORAGE_URI` to a persistent Redis service for multi-worker deployments. The in-memory limiter is suitable only for local development/small single-process use.
- Configure SMTP and test an enquiry end to end.
- Set `FLASK_DEBUG=false` in production.
- Add a privacy notice appropriate to how you handle enquiries and retention.

## Production start command

```bash
gunicorn --workers 2 --bind 0.0.0.0:8000 app:app
```

This is a production-oriented starter, not a substitute for deployment-specific security review, monitoring, backups or testing.

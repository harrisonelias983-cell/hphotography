
import os
import re
import smtplib

from email.message import EmailMessage

from flask import (
    Flask,
    render_template,
    request,
    flash,
    redirect,
    url_for,
    send_from_directory,
    abort,
)

from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address


# --------------------------------------------------
# APPLICATION SETUP
# --------------------------------------------------

ROOT = os.path.abspath(os.path.dirname(__file__))

app = Flask(
    __name__,
    template_folder=ROOT,
    static_folder=None
)

app.config["SECRET_KEY"] = os.getenv(
    "SECRET_KEY",
    "local-development-only-change-this"
)

app.config["MAX_CONTENT_LENGTH"] = 1 * 1024 * 1024

csrf = CSRFProtect(app)

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["200 per day", "50 per hour"],
    storage_uri=os.getenv("RATELIMIT_STORAGE_URI", "memory://")
)


# --------------------------------------------------
# PHOTOGRAPHY PACKAGES
# --------------------------------------------------

PACKAGES = [
    {
        "name": "Essential",
        "tagline": "The key moments, thoughtfully captured.",
        "description": "Ideal for smaller events and shorter celebrations.",
        "includes": [
            "Pre-event conversation",
            "Focused event coverage",
            "Edited digital photographs"
        ]
    },
    {
        "name": "Signature",
        "tagline": "More time to capture the atmosphere.",
        "description": "For events that deserve broader coverage.",
        "includes": [
            "Pre-event planning",
            "Extended event coverage",
            "Curated edited gallery"
        ],
        "featured": True
    },
    {
        "name": "Full Story",
        "tagline": "From the first moments to the final details.",
        "description": "For full-day events and larger occasions.",
        "includes": [
            "Detailed event planning",
            "Comprehensive event coverage",
            "Full edited highlight gallery"
        ]
    }
]


# --------------------------------------------------
# CSS FILE
# Your existing style.css is in the root directory.
# This route serves only that specific stylesheet.
# --------------------------------------------------

@app.get("/static/<path:filename>", endpoint="static")
def static_assets(filename):
    if filename == "css/style.css":
        return send_from_directory(ROOT, "style.css")

    # The uploaded event photographs currently live in
    # static/static/images/events in the GitHub repository.
    if filename.startswith("images/events/"):
        return send_from_directory(
            os.path.join(ROOT, "static", "static"),
            filename
        )

    abort(404)


# --------------------------------------------------
# EMAIL DELIVERY
# --------------------------------------------------

def send_enquiry_email(data):

    host = os.getenv("SMTP_HOST")
    username = os.getenv("SMTP_USERNAME")
    password = os.getenv("SMTP_PASSWORD")
    recipient = os.getenv("ENQUIRY_RECIPIENT")
    sender = os.getenv("SMTP_FROM")

    if not all([host, username, password, recipient, sender]):
        app.logger.warning("SMTP is not configured.")
        return False

    email = EmailMessage()

    email["Subject"] = (
        f"Website enquiry: {data['package']}"
    )

    email["From"] = sender
    email["To"] = recipient
    email["Reply-To"] = data["email"]

    email.set_content(
        f"New H Photography enquiry\n\n"
        f"Name: {data['name']}\n"
        f"Email: {data['email']}\n"
        f"Package: {data['package']}\n"
        f"Preferred date: {data['date'] or 'Not supplied'}\n\n"
        f"Message:\n{data['message']}"
    )

    port = int(os.getenv("SMTP_PORT", "587"))

    with smtplib.SMTP(host, port, timeout=15) as server:
        server.starttls()
        server.login(username, password)
        server.send_message(email)

    return True


# --------------------------------------------------
# HOMEPAGE
# --------------------------------------------------

@app.get("/")
def home():
    event_dir = os.path.join(
        ROOT, "static", "static", "images", "events"
    )
    allowed_extensions = {".jpg", ".jpeg", ".png", ".webp"}
    event_photos = []

    if os.path.isdir(event_dir):
        event_photos = sorted(
            filename
            for filename in os.listdir(event_dir)
            if os.path.splitext(filename)[1].lower() in allowed_extensions
        )

    return render_template(
        "index.html",
        packages=PACKAGES,
        event_photos=event_photos
    )


# --------------------------------------------------
# ENQUIRY FORM
# --------------------------------------------------

@app.post("/enquire")
@limiter.limit("5 per hour")
def enquire():

    # Spam protection
    if request.form.get("website", "").strip():
        return redirect(url_for("home") + "#contact")

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    package = request.form.get("package", "").strip()
    date = request.form.get("date", "").strip()
    message = request.form.get("message", "").strip()

    allowed_packages = {
        item["name"] for item in PACKAGES
    }

    if not name or len(name) > 100:
        flash("Please enter your name.", "error")

    elif (
        len(email) > 254
        or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
    ):
        flash("Please enter a valid email address.", "error")

    elif package not in allowed_packages:
        flash("Please select a valid package.", "error")

    elif not message or len(message) > 4000:
        flash("Please enter a message.", "error")

    else:

        data = {
            "name": name,
            "email": email,
            "package": package,
            "date": date,
            "message": message
        }

        try:
            sent = send_enquiry_email(data)

            if sent:
                flash(
                    "Thank you! Your enquiry has been sent.",
                    "success"
                )
            else:
                flash(
                    "Your enquiry form works, but email delivery "
                    "has not been configured yet.",
                    "warning"
                )

        except (OSError, smtplib.SMTPException):
            app.logger.exception("Email delivery failed.")

            flash(
                "We couldn't send your enquiry. "
                "Please use the email link instead.",
                "error"
            )

    return redirect(url_for("home") + "#contact")


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health():
    return {"status": "online", "website": "H Photography"}


# --------------------------------------------------
# ERROR HANDLING
# --------------------------------------------------

@app.errorhandler(413)
def too_large(error):
    flash("Your submission was too large.", "error")
    return redirect(url_for("home") + "#contact")


# --------------------------------------------------
# LOCAL DEVELOPMENT
# --------------------------------------------------

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 5000)),
        debug=False
    )


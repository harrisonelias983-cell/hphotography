import os
import smtplib
from email.message import EmailMessage
from flask import Flask, render_template, request, flash, redirect, url_for
from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-only-change-this-before-deployment")
app.config["MAX_CONTENT_LENGTH"] = 1 * 1024 * 1024

csrf = CSRFProtect(app)
limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["200 per day", "50 per hour"],
    storage_uri=os.getenv("RATELIMIT_STORAGE_URI", "memory://"),
)

PACKAGES = [
    {
        "name": "Essential",
        "tagline": "A simple, considered session.",
        "description": "Ideal for portraits, personal projects and individual shoots.",
        "includes": ["Pre-shoot conversation", "One photography session", "Carefully edited digital images"],
    },
    {
        "name": "Signature",
        "tagline": "A little more room to tell the story.",
        "description": "For people, places and creative projects that need extra coverage.",
        "includes": ["Planning and creative direction", "Extended photography session", "Curated edited digital gallery"],
        "featured": True,
    },
    {
        "name": "Full Story",
        "tagline": "Thoughtful coverage from beginning to end.",
        "description": "For events and larger projects where every detail matters.",
        "includes": ["Pre-event planning", "Extended event coverage", "Edited highlight gallery"],
    },
]

def send_enquiry_email(data):
    """Send an enquiry when SMTP settings are configured."""
    host = os.getenv("SMTP_HOST")
    username = os.getenv("SMTP_USERNAME")
    password = os.getenv("SMTP_PASSWORD")
    recipient = os.getenv("ENQUIRY_RECIPIENT")
    sender = os.getenv("SMTP_FROM")

    if not all([host, username, password, recipient, sender]):
        app.logger.warning("SMTP is not configured; enquiry was not emailed.")
        return False

    message = EmailMessage()
    message["Subject"] = f"Website enquiry: {data['package']}"
    message["From"] = sender
    message["To"] = recipient
    message["Reply-To"] = data["email"]
    message.set_content(
        f"New H Photography website enquiry\n\n"
        f"Name: {data['name']}\n"
        f"Email: {data['email']}\n"
        f"Selected package: {data['package']}\n"
        f"Preferred date: {data['date'] or 'Not supplied'}\n\n"
        f"Message:\n{data['message']}\n"
    )

    port = int(os.getenv("SMTP_PORT", "587"))
    with smtplib.SMTP(host, port, timeout=15) as server:
        server.starttls()
        server.login(username, password)
        server.send_message(message)
    return True


@app.get("/")
def home():
    return render_template("index.html", packages=PACKAGES)


@app.post("/enquire")
@limiter.limit("5 per hour")
def enquire():
    # Honeypot field: normal visitors leave this hidden field empty.
    if request.form.get("website", "").strip():
        return redirect(url_for("home") + "#contact")

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    package = request.form.get("package", "").strip()
    date = request.form.get("date", "").strip()
    message = request.form.get("message", "").strip()

    allowed_packages = {item["name"] for item in PACKAGES}
    if not name or len(name) > 100:
        flash("Please enter your name (up to 100 characters).", "error")
    elif not email or len(email) > 254 or "@" not in email:
        flash("Please enter a valid email address.", "error")
    elif package not in allowed_packages:
        flash("Please choose one of the listed packages.", "error")
    elif not message or len(message) > 4000:
        flash("Please add a message (up to 4,000 characters).", "error")
    else:
        data = {"name": name, "email": email, "package": package, "date": date, "message": message}
        try:
            sent = send_enquiry_email(data)
            if sent:
                flash("Thank you. Your enquiry has been sent successfully.", "success")
            else:
                flash("Your form is working, but email delivery is not configured yet. Please use the email link below for now.", "warning")
        except (OSError, smtplib.SMTPException) as exc:
            app.logger.exception("Could not send enquiry email: %s", exc)
            flash("We couldn't send your enquiry just now. Please use the email link below.", "error")
    return redirect(url_for("home") + "#contact")


@app.errorhandler(413)
def too_large(_error):
    flash("Your submission was too large. Please shorten your message and try again.", "error")
    return redirect(url_for("home") + "#contact")


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")

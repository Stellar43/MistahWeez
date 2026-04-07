import os
from fastapi import APIRouter, Request, Form
from fastapi.responses import JSONResponse
from services.ai_service import get_ai_response
from database import save_conversation

try:
    import sendgrid
    from sendgrid.helpers.mail import Mail
    SENDGRID_AVAILABLE = True
except ImportError:
    SENDGRID_AVAILABLE = False

router = APIRouter()

SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY", "")
EMAIL_FROM = os.getenv("EMAIL_FROM", "assistant@example.com")


async def send_email_reply(to: str, subject: str, body: str):
    """Send an email reply via SendGrid."""
    if not SENDGRID_AVAILABLE or not SENDGRID_API_KEY:
        return
    try:
        sg = sendgrid.SendGridAPIClient(api_key=SENDGRID_API_KEY)
        message = Mail(
            from_email=EMAIL_FROM,
            to_emails=to,
            subject=f"Re: {subject}" if not subject.startswith("Re:") else subject,
            plain_text_content=body,
        )
        sg.send(message)
    except Exception:
        pass


@router.post("/incoming")
async def email_incoming(request: Request):
    """Handle incoming emails from SendGrid Inbound Parse."""
    form = await request.form()

    from_email = form.get("from", "unknown@example.com")
    subject = form.get("subject", "(geen onderwerp)")
    text_body = form.get("text", "") or form.get("html", "")

    # Extract sender name + email
    sender_display = from_email
    user_message = f"E-mail van: {sender_display}\nOnderwerp: {subject}\n\nBericht:\n{text_body[:3000]}"

    try:
        ai_response = await get_ai_response(user_message)
    except Exception as e:
        ai_response = f"Kon e-mail niet verwerken: {e}"

    await save_conversation("email", from_email, user_message, ai_response)

    # Reply to sender
    await send_email_reply(from_email, subject, ai_response)

    return JSONResponse({"status": "ok"})

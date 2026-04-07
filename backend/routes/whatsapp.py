import os
import base64
import httpx
from fastapi import APIRouter, Request, Form
from fastapi.responses import Response
from services.ai_service import get_ai_response
from database import save_conversation

router = APIRouter()

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")


@router.post("/incoming")
async def whatsapp_incoming(
    request: Request,
    From: str = Form(default=""),
    Body: str = Form(default=""),
    MediaUrl0: str = Form(default=None),
    MediaContentType0: str = Form(default=None),
    NumMedia: str = Form(default="0"),
    TranscriptionText: str = Form(default=None),
):
    """Handle incoming WhatsApp messages from Twilio."""
    sender = From.replace("whatsapp:", "")
    user_message = Body.strip()

    # Handle voice messages (transcription from Twilio)
    if TranscriptionText:
        user_message = f"[Voicebericht getranscribeerd]: {TranscriptionText}"

    # Handle media (images)
    image_data = None
    if int(NumMedia) > 0 and MediaUrl0 and MediaContentType0:
        if MediaContentType0.startswith("image/"):
            try:
                async with httpx.AsyncClient() as http_client:
                    resp = await http_client.get(
                        MediaUrl0,
                        auth=(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN),
                        follow_redirects=True,
                    )
                    if resp.status_code == 200:
                        img_b64 = base64.standard_b64encode(resp.content).decode("utf-8")
                        image_data = {
                            "media_type": MediaContentType0,
                            "data": img_b64,
                        }
                        if not user_message:
                            user_message = "Wat zie je op deze foto?"
            except Exception:
                pass
        elif MediaContentType0 == "audio/ogg":
            if not user_message:
                user_message = "[Spraakbericht ontvangen - transcriptie niet beschikbaar]"

    if not user_message and not image_data:
        return Response(content="<Response/>", media_type="application/xml")

    # Get AI response
    try:
        ai_response = await get_ai_response(user_message, image_data)
    except Exception as e:
        ai_response = f"Sorry, er ging iets mis: {e}"

    await save_conversation("whatsapp", sender, user_message, ai_response, MediaUrl0)

    # Respond via TwiML (max 1600 chars per WhatsApp message)
    safe_response = ai_response[:1580]
    twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Message>{safe_response}</Message>
</Response>"""

    return Response(content=twiml, media_type="application/xml")

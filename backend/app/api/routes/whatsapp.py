"""
routes pour l'integration whatsapp via twilio.
"""

from fastapi import APIRouter, Request

router = APIRouter()


@router.post("/webhook")
async def whatsapp_webhook(request: Request):
    """webhook pour recevoir les messages whatsapp entrants."""
    # todo: implementer le traitement des messages
    body = await request.form()
    return {"message": "webhook received"}


@router.get("/webhook")
async def verify_webhook(hub_mode: str = "", hub_challenge: str = ""):
    """verification du webhook par twilio/whatsapp."""
    return hub_challenge


"""
service d'integration whatsapp via twilio.
"""

from twilio.rest import Client

from app.config import get_settings

settings = get_settings()


class WhatsAppService:
    """service pour envoyer des messages whatsapp."""
    
    def __init__(self):
        if settings.twilio_account_sid and settings.twilio_auth_token:
            self.client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
        else:
            self.client = None
    
    def send_message(self, to: str, body: str) -> bool:
        """envoie un message whatsapp."""
        if not self.client:
            return False
        
        try:
            self.client.messages.create(
                body=body,
                from_=f"whatsapp:{settings.twilio_whatsapp_number}",
                to=f"whatsapp:{to}"
            )
            return True
        except Exception:
            return False
    
    def send_quiz(self, to: str, question: dict) -> bool:
        """envoie une question de quiz formatee."""
        # todo: formater avec boutons interactifs
        body = f"Question: {question.get('content', '')}"
        return self.send_message(to, body)


"""
configuration celery pour les taches planifiees.
"""

from celery import Celery
from celery.schedules import crontab

from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "orion",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Africa/Ouagadougou",
    enable_utc=True,
)

# taches planifiees
celery_app.conf.beat_schedule = {
    "send-daily-quiz": {
        "task": "app.tasks.celery_app.send_daily_quizzes",
        "schedule": crontab(hour=8, minute=0),  # tous les jours a 8h
    },
}


@celery_app.task
def send_daily_quizzes():
    """envoie les quiz quotidiens a tous les utilisateurs actifs."""
    # todo: implementer
    pass


@celery_app.task
def send_reminder(user_id: int, message: str):
    """envoie un rappel a un utilisateur."""
    # todo: implementer
    pass


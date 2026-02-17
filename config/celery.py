import os

from celery import Celery
from celery.schedules import crontab

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

app = Celery("healthcare_claim_analyzer")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks(["claim_analyzer.tasks"])

app.conf.beat_schedule = {
    "poll-claim-status": {
        "task": "claim_analyzer.tasks.polling.poll_all_batches",
        "schedule": crontab(minute="*/5"),
    },
    "analyze-rejection-patterns": {
        "task": "claim_analyzer.tasks.analytics.analyze_rejection_patterns",
        "schedule": crontab(hour=2, minute=0),
    },
}

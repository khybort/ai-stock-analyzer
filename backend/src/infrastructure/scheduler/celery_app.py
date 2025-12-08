"""Celery application setup"""
from celery import Celery
from celery.schedules import crontab
from src.config import settings

celery_app = Celery(
    "stock_analyzer",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=['src.infrastructure.scheduler.tasks'],  # Include tasks module
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
    beat_schedule={
        # Check and execute scheduled analyses every 10 minutes
        'check-scheduled-analyses': {
            'task': 'check_and_execute_schedules',
            'schedule': crontab(minute='*/10'),  # Every 10 minutes
        },
        # Fetch stock prices every 15 minutes (reduced to avoid rate limits)
        'fetch-watched-stock-prices': {
            'task': 'fetch_watched_stock_prices',
            'schedule': crontab(minute='*/15'),  # Every 15 minutes
        },
    },
)


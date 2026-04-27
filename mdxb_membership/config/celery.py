"""Celery configuration for background tasks (emails, reminders, renewals)."""
import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('mdxb_membership')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

# Periodic schedule (overridden by django-celery-beat DB if used)
app.conf.beat_schedule = {
    'monthly-payment-reminders': {
        'task': 'payments.tasks.send_monthly_reminders',
        # Run on the 1st of each month at 09:00 Dubai time
        'schedule': crontab(hour=9, minute=0, day_of_month=1),
    },
    'yearly-renewal-reminders': {
        'task': 'cards.tasks.send_renewal_reminders',
        # Run daily at 10:00; task itself filters cards expiring soon
        'schedule': crontab(hour=10, minute=0),
    },
    'generate-monthly-invoices': {
        'task': 'payments.tasks.generate_monthly_invoices',
        # Run on the 1st of each month at 00:30
        'schedule': crontab(hour=0, minute=30, day_of_month=1),
    },
}


@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')

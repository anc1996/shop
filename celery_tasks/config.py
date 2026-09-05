"""Celery configuration for the Shop project.

The module is loaded after :mod:`celery_tasks.main` initializes Django. It
intentionally imports only Shop task modules; services belonging to other
projects are managed by their own systemd units.
"""

from django.conf import settings


broker_url = settings.CELERY_BROKER_URL
result_backend = settings.CELERY_RESULT_BACKEND
# Keep startup behavior explicit for Celery 6 compatibility.
broker_connection_retry_on_startup = True
result_expires = 2 * 3600
timezone = settings.CELERY_TIMEZONE
result_serializer = 'json'
task_default_queue = settings.CELERY_TASK_DEFAULT_QUEUE
task_routes = settings.CELERY_TASK_ROUTES
beat_schedule = settings.CELERY_BEAT_SCHEDULE

# Explicit imports keep task registration deterministic for the standalone
# worker and avoid discovering unrelated applications on the host.
imports = [
    'celery_tasks.send_sms_code.tasks',
    'celery_tasks.email.tasks',
    'celery_tasks.static_details.tasks',
]

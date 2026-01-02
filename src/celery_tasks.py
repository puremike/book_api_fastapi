from celery import Celery
from asgiref.sync import async_to_sync

from src import mail
from src.mail import create_message

c_app: Celery = Celery()

c_app.config_from_object("src.config")  # type: ignore


@c_app.task()  # type: ignore
def send_email_task(recipients: list[str], subject: str, body: str):
    message = create_message(
        recipients=recipients,  # type: ignore
        subject=subject,
        body=body,
    )
    async_to_sync(mail.send_message)(message)  # type: ignore


# To initialize Celery worker, run the following command in terminal:
# celery -A src.celery_tasks.c_app worker --loglevel=info

# you can also use celery with flower for monitoring
# pip install flower
# celery -A src.celery_tasks.c_app flower

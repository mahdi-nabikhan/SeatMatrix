import logging

from celery import shared_task
from django_tenants.utils import schema_context

from notifications.services import send_ticket_purchase_notifications

logger = logging.getLogger(__name__)


@shared_task(name="notifications.tasks.send_order_confirmation_task")
def send_order_confirmation_task(schema_name: str, order_id: int) -> None:
    """Celery task that dispatches purchase notifications inside the given tenant schema.

    Args:
        schema_name: Target tenant PostgreSQL schema name.
        order_id: Primary key of the confirmed `Order`.
    """
    try:
        with schema_context(schema_name):
            send_ticket_purchase_notifications(order_id=order_id)
    except Exception:
        logger.exception(
            "Unhandled error in send_order_confirmation_task (schema=%s, order_id=%s)",
            schema_name,
            order_id,
        )
        raise

import logging
from django.db.models.signals import post_save, pre_save
from django.db import transaction
from django.dispatch import receiver

from .email_service import (
    send_order_payment_ready_email,
    send_order_status_email,
    send_payment_confirmation_email,
)
from .models import Order, PaymentTransaction

logger = logging.getLogger(__name__)


@receiver(pre_save, sender=Order)
def remember_prior_order_status(sender, instance, **kwargs):
    instance._order_before_save = sender.objects.filter(pk=instance.pk).values("status", "pharmacist_approved_at").first() if instance.pk else None


@receiver(post_save, sender=Order)
def notify_order_status_change(sender, instance, created, **kwargs):
    previous = getattr(instance, "_order_before_save", None)
    if created or not previous:
        return
    if instance.rx_approval_required and instance.status == Order.Status.PLACED and instance.pharmacist_approved_at and not previous["pharmacist_approved_at"]:
        transaction.on_commit(lambda: send_order_payment_ready_email(instance))
    elif previous["status"] != instance.status:
        rejected_rx = (
            previous["status"] == Order.Status.PENDING_RX
            and instance.status == Order.Status.CANCELLED
            and (instance.status_note or "").startswith("Prescription rejected:")
        )
        if not rejected_rx:
            status = instance.status
            note = instance.status_note
            transaction.on_commit(lambda: send_order_status_email(instance, status, note))


@receiver(pre_save, sender=PaymentTransaction)
def remember_payment_status(sender, instance, **kwargs):
    try:
        instance._status_before_save = sender.objects.only("status").get(pk=instance.pk).status if instance.pk else None
    except sender.DoesNotExist:
        instance._status_before_save = None


@receiver(post_save, sender=PaymentTransaction)
def notify_successful_payment(sender, instance, created, **kwargs):
    if instance.status == PaymentTransaction.Status.SUCCESS and getattr(instance, "_status_before_save", None) != PaymentTransaction.Status.SUCCESS:
        transaction.on_commit(lambda: send_payment_confirmation_email(instance.order, instance))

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
    if not instance.pk:
        instance._status_before_save = None
        return
    try:
        instance._status_before_save = sender.objects.only("status").get(pk=instance.pk).status
    except sender.DoesNotExist:
        instance._status_before_save = None


@receiver(post_save, sender=Order)
def notify_order_status_change(sender, instance, created, **kwargs):
    previous = getattr(instance, "_status_before_save", None)
    if not created and previous and previous != instance.status:
        if previous == Order.Status.PENDING_RX and instance.status == Order.Status.PLACED and instance.pharmacist_approved_at:
            transaction.on_commit(lambda: send_order_payment_ready_email(instance))
        elif (
            previous == Order.Status.PENDING_RX
            and instance.status == Order.Status.CANCELLED
            and (instance.status_note or "").startswith("Prescription rejected:")
        ):
            return
        else:
            transaction.on_commit(lambda: send_order_status_email(instance, instance.status, instance.status_note))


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

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import Order, PaymentTransaction


FULFILMENT_STATUSES = {
    Order.Status.PROCESSING,
    Order.Status.SHIPPED,
    Order.Status.OUT_FOR_DELIVERY,
    Order.Status.DELIVERED,
}


def validate_order_status(order, status, *, confirm_cash_collected=False):
    if status not in Order.Status.values:
        raise ValidationError("Invalid order status.")
    if confirm_cash_collected and (not order.is_cash_on_delivery or status != Order.Status.DELIVERED):
        raise ValidationError("Cash collection can only be confirmed when marking a cash on delivery order as delivered.")
    if status not in FULFILMENT_STATUSES:
        return
    if order.rx_approval_required and not order.pharmacist_approved_at:
        raise ValidationError("A pharmacist must approve this order first.")
    if order.is_cash_on_delivery:
        if status == Order.Status.DELIVERED and not (order.payment_collected_at or confirm_cash_collected):
            raise ValidationError("Confirm that cash was collected before marking this order as delivered.")
    elif not order.has_confirmed_payment:
        raise ValidationError("Payment must be confirmed before fulfilment.")


@transaction.atomic
def update_order(order_id, changes, *, confirm_cash_collected=False):
    """Apply a staff order update and record cash collection once."""
    order = Order.objects.select_for_update().get(pk=order_id)
    new_status = changes.get("status", order.status)
    validate_order_status(order, new_status, confirm_cash_collected=confirm_cash_collected)
    fields = set(changes)
    for field, value in changes.items():
        setattr(order, field, value)

    if new_status == Order.Status.DELIVERED and not order.delivered_at:
        order.delivered_at = timezone.now()
        fields.add("delivered_at")
    collect_cash = confirm_cash_collected and not order.payment_collected_at
    if collect_cash:
        order.payment_collected_at = timezone.now()
        fields.add("payment_collected_at")

    if fields:
        order.save(update_fields=fields | {"updated_at"})
    if collect_cash:
        PaymentTransaction.objects.create(
            order=order,
            amount=order.total_amount,
            method=Order.PaymentMethod.CASH_ON_DELIVERY,
            status=PaymentTransaction.Status.SUCCESS,
        )
    return order

"""
Release all Rx orders that have an approved prescription but no pharmacist_approved_at
"""
import os, django
os.environ['DJANGO_SETTINGS_MODULE'] = 'hane_pharmacy.settings'
django.setup()

from django.utils import timezone
from core.models import Order, Prescription, User

# Find orders with approved prescription but not released for payment
orders = Order.objects.filter(
    rx_approval_required=True,
    pharmacist_approved_at__isnull=True,
    prescription__status='approved'
).exclude(status__in=['cancelled', 'delivered']).select_related('prescription', 'user')

print(f"Found {orders.count()} order(s) to release\n")

# Get admin user to mark as approver
admin = User.objects.filter(is_superuser=True).first() or User.objects.filter(role='admin').first()

for order in orders:
    print(f"Releasing order: {order.order_number}")
    print(f"  User: {order.user.email}")
    print(f"  Current status: {order.status}")
    print(f"  Prescription: #{order.prescription.id} ({order.prescription.status})")
    
    order.pharmacist_approved_by = admin
    order.pharmacist_approved_at = timezone.now()
    order.status = Order.Status.PLACED
    order.status_note = "Prescription approved. Order released for payment."
    order.save(update_fields=[
        "pharmacist_approved_by", "pharmacist_approved_at",
        "status", "status_note", "updated_at"
    ])
    
    print(f"  ✅ Released! New status: {order.status}")
    print(f"  ✅ pharmacist_approved_at: {order.pharmacist_approved_at}")
    print()

print("Done! Now go back to the checkout page — Razorpay should open automatically.")

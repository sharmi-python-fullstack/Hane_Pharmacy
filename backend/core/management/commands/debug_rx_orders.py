"""
Debug command to check prescription and order linkages for Rx orders.
Usage: python manage.py debug_rx_orders
"""
from django.core.management.base import BaseCommand
from core.models import Order, Prescription


class Command(BaseCommand):
    help = "Debug prescription-order linkages for Rx approval workflow"

    def handle(self, *args, **options):
        self.stdout.write("\n=== Checking Rx Orders ===\n")
        
        # Find all Rx orders that need approval
        pending_rx_orders = Order.objects.filter(
            rx_approval_required=True,
            pharmacist_approved_at__isnull=True
        ).exclude(
            status__in=[Order.Status.CANCELLED, Order.Status.DELIVERED]
        ).select_related('prescription', 'user')
        
        self.stdout.write(f"Found {pending_rx_orders.count()} Rx orders needing approval:\n")
        
        for order in pending_rx_orders:
            self.stdout.write(f"\n  Order #{order.order_number}")
            self.stdout.write(f"    - User: {order.user.email}")
            self.stdout.write(f"    - Status: {order.status}")
            self.stdout.write(f"    - Rx approval required: {order.rx_approval_required}")
            self.stdout.write(f"    - Pharmacist approved at: {order.pharmacist_approved_at}")
            
            if order.prescription:
                self.stdout.write(f"    - Prescription ID: {order.prescription.id}")
                self.stdout.write(f"    - Prescription status: {order.prescription.status}")
                self.stdout.write(f"    - Prescription reviewed: {order.prescription.reviewed_at}")
            else:
                self.stdout.write(f"    - ⚠️  NO PRESCRIPTION LINKED!")
        
        self.stdout.write("\n=== Checking Prescriptions ===\n")
        
        # Find all pending prescriptions
        pending_prescriptions = Prescription.objects.filter(
            status__in=[Prescription.Status.PENDING, Prescription.Status.PROCESSING]
        ).prefetch_related('orders')
        
        self.stdout.write(f"Found {pending_prescriptions.count()} prescriptions pending review:\n")
        
        for prescription in pending_prescriptions:
            self.stdout.write(f"\n  Prescription #{prescription.id}")
            self.stdout.write(f"    - User: {prescription.user.email}")
            self.stdout.write(f"    - Status: {prescription.status}")
            self.stdout.write(f"    - Created: {prescription.created_at}")
            
            linked_orders = prescription.orders.all()
            self.stdout.write(f"    - Linked orders: {linked_orders.count()}")
            
            for order in linked_orders:
                self.stdout.write(f"      • Order {order.order_number}: {order.status} (approved_at: {order.pharmacist_approved_at})")
        
        self.stdout.write("\n=== Done ===\n")

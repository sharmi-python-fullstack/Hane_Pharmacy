from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from core.email_service import send_abandoned_cart_email
from core.models import Cart


class Command(BaseCommand):
    help = "Email logged-in customers whose active cart has been idle for two hours; each cart is reminded once."

    def handle(self, *args, **options):
        cutoff = timezone.now() - timedelta(hours=2)
        carts = Cart.objects.filter(reminder_sent=False, last_activity_at__lte=cutoff, items__isnull=False).select_related("user").prefetch_related("items__product").distinct()
        sent = 0
        for cart in carts:
            if send_abandoned_cart_email(cart):
                cart.reminder_sent = True
                cart.save(update_fields=["reminder_sent", "updated_at"])
                sent += 1
        self.stdout.write(self.style.SUCCESS(f"Sent {sent} abandoned cart reminder(s)."))

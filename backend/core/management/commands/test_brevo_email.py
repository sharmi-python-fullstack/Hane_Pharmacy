from django.core.management.base import BaseCommand, CommandError
from core.email_service import _layout, _send


class Command(BaseCommand):
    help = "Send a Brevo SMTP test email. Usage: python manage.py test_brevo_email recipient@example.com"

    def add_arguments(self, parser):
        parser.add_argument("recipient_email")

    def handle(self, *args, **options):
        recipient = options["recipient_email"]
        ok = _send("Hane Pharmacy · Brevo SMTP test", recipient, "Brevo SMTP is connected to Hane Pharmacy.", _layout("Brevo is connected", "<p>This test confirms that Hane Pharmacy can send secure transactional emails through Brevo SMTP.</p>"))
        if not ok:
            raise CommandError("SMTP delivery failed. Check BREVO_SMTP_LOGIN, BREVO_SMTP_KEY and the verified sender in .env.")
        self.stdout.write(self.style.SUCCESS(f"Test email sent to {recipient}"))

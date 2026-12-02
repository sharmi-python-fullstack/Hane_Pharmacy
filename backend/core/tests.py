from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from .models import Cart, CartItem, Category, Order, Prescription, Product, User


class HealthCheckTests(SimpleTestCase):
    def test_api_root_returns_service_status(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "status": "ok",
            "service": "hane-pharmacy-api",
            "health": "/api/health/",
        })

    def test_health_endpoint_returns_service_status(self):
        response = self.client.get("/api/health/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "service": "hane-pharmacy-api"})


class SeedDataProductionSafetyTests(TestCase):
    @override_settings(DEBUG=False)
    def test_seed_does_not_create_predictable_demo_accounts_in_production(self):
        output = StringIO()
        call_command("seed_data", stdout=output)

        self.assertFalse(User.objects.filter(email="admin@hanepharmacy.test").exists())
        self.assertNotIn("HaneDemo@123", output.getvalue())
        self.assertEqual(Product.objects.get(sku="HANE-001").image_url, "/products/hane-001.svg")


class CheckoutSafetyTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="customer@example.com", password="Testing!123")
        self.admin = User.objects.create_user(email="admin@example.com", password="Testing!123", role="admin")
        self.category = Category.objects.create(name="Tests")
        self.product = Product.objects.create(name="Example Rx", sku="rx-test", category=self.category, product_type="rx", description="Test", price=Decimal("50.00"), mrp=Decimal("60.00"), stock_quantity=2)
        self.cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=self.cart, product=self.product, quantity=1)
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        self.address = {"full_name": "Customer", "phone": "1234567890", "line1": "1 Main Road", "city": "City", "state": "State", "postal_code": "123456"}

    def test_rx_requires_prescription(self):
        result = self.client.post("/api/orders/", {"shipping_address": self.address}, format="json")
        self.assertEqual(result.status_code, 400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 2)

    @patch("core.views.send_order_confirmation_email")
    def test_each_rx_order_needs_specific_approval_and_cannot_be_bypassed(self, send_email):
        prescription = Prescription.objects.create(user=self.user, image="prescriptions/test.jpg", status="approved")
        result = self.client.post("/api/orders/", {"shipping_address": self.address, "prescription_id": prescription.id}, format="json")
        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.data["status"], "pending_rx")
        order = Order.objects.get(id=result.data["id"])
        self.assertEqual(self.client.post("/api/payments/create-order/", {"order_number": order.order_number}, format="json").status_code, 400)
        self.assertEqual(self.client.put(f"/api/orders/{order.id}/", {"status": "placed"}, format="json").status_code, 405)
        self.assertEqual(self.client.delete(f"/api/orders/{order.id}/").status_code, 405)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.patch(f"/api/orders/{order.id}/", {"status": "shipped"}, format="json").status_code, 400)
        with patch("core.signals.send_order_status_email"):
            approved = self.client.post(f"/api/orders/{order.id}/approve_prescription/", {}, format="json")
        self.assertEqual(approved.status_code, 200)
        self.assertEqual(self.client.patch(f"/api/orders/{order.id}/", {"status": "shipped"}, format="json").status_code, 400)

    def test_customer_cannot_edit_prescription(self):
        prescription = Prescription.objects.create(user=self.user, image="prescriptions/test.jpg")
        result = self.client.patch(f"/api/prescriptions/{prescription.id}/", {"status": "approved"}, format="json")
        self.assertEqual(result.status_code, 405)

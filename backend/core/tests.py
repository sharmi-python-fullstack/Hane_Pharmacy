import json
from decimal import Decimal
from io import StringIO
from types import SimpleNamespace
from unittest.mock import patch

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from .ai_services import chatbot_reply
from .email_service import send_abandoned_cart_email, send_order_status_email, send_registration_otp_email
from .models import Cart, CartItem, Category, ChatLog, Order, Prescription, Product, ProductImage, SiteContentCMS, User


class BrevoEmailDeliveryTests(SimpleTestCase):
    @override_settings(
        BREVO_API_KEY="test-api-key",
        DEFAULT_FROM_EMAIL="Hane Pharmacy <sender@example.com>",
    )
    @patch("core.email_service.urlopen")
    def test_registration_email_uses_brevo_http_api(self, urlopen):
        urlopen.return_value.__enter__.return_value.status = 201

        self.assertTrue(send_registration_otp_email("customer@example.com", "123456"))

        request = urlopen.call_args[0][0]
        self.assertEqual(request.full_url, "https://api.brevo.com/v3/smtp/email")
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(request.get_header("Api-key"), "test-api-key")
        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(payload["sender"], {"name": "Hane Pharmacy", "email": "sender@example.com"})
        self.assertEqual(payload["to"], [{"email": "customer@example.com"}])
        self.assertIn("123456", payload["textContent"])

    @override_settings(BREVO_API_KEY="test-api-key")
    @patch("core.email_service.urlopen", side_effect=OSError("network unavailable"))
    def test_brevo_http_api_failure_is_reported(self, _urlopen):
        self.assertFalse(send_registration_otp_email("customer@example.com", "123456"))


class TransactionalEmailContentTests(SimpleTestCase):
    def setUp(self):
        self.order = SimpleNamespace(
            Status=Order.Status,
            order_number="HANE-260101-123456",
            tracking_url="https://courier.example/track/123",
            user=SimpleNamespace(email="customer@example.com"),
        )

    @patch("core.email_service._send")
    def test_out_for_delivery_notice_has_specific_message_and_tracking_link(self, send):
        send_order_status_email(self.order, Order.Status.OUT_FOR_DELIVERY)

        subject, recipient, text, html = send.call_args.args
        self.assertIn("Out for Delivery", subject)
        self.assertEqual(recipient, "customer@example.com")
        self.assertIn("out for delivery today", text)
        self.assertIn(self.order.tracking_url, html)

    @patch("core.email_service._send")
    def test_delivered_cancellation_and_delay_have_clear_messages(self, send):
        for status, expected in (
            (Order.Status.DELIVERED, "has been delivered"),
            (Order.Status.CANCELLED, "has been cancelled"),
            (Order.Status.DELAYED, "delivery is delayed"),
        ):
            with self.subTest(status=status):
                send_order_status_email(self.order, status)
                self.assertIn(expected, send.call_args.args[2])


class CustomerCommunicationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="customer@example.com", password="Testing!123")
        self.admin = User.objects.create_user(email="admin@example.com", password="Testing!123", role="admin")
        self.category = Category.objects.create(name="Communication tests")
        self.product = Product.objects.create(
            name="Example wellness product",
            sku="email-image-test",
            category=self.category,
            description="Test product",
            price=Decimal("12.00"),
            mrp=Decimal("15.00"),
            image_url="/products/hane-001.svg",
        )
        self.client = APIClient()

    @override_settings(FRONTEND_URL="https://shop.example", BACKEND_PUBLIC_URL="https://api.example")
    @patch("core.email_service._send")
    def test_abandoned_cart_email_has_thumbnail_and_direct_checkout_link(self, send):
        cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=cart, product=self.product, quantity=2)

        self.assertTrue(send_abandoned_cart_email(cart))

        _, recipient, text, html = send.call_args.args
        self.assertEqual(recipient, self.user.email)
        self.assertIn("https://shop.example/checkout", text)
        self.assertIn('src="https://shop.example/products/hane-001.svg"', html)
        self.assertIn('href="https://shop.example/checkout"', html)

    def test_chatbot_answers_admin_managed_faq_and_admin_can_review_chats(self):
        SiteContentCMS.objects.create(
            key="about-us",
            page="about",
            data={"faqs": [{"q": "How do I track my order?", "a": "Use the Track Order page with your order number."}]},
        )
        answer = self.client.post("/api/chatbot/", {"message": "How can I track my order?"}, format="json")
        self.assertEqual(answer.status_code, 200)
        self.assertEqual(answer.data["answer"], "Use the Track Order page with your order number.")
        self.assertEqual(ChatLog.objects.count(), 1)

        self.client.force_authenticate(self.admin)
        chat_list = self.client.get("/api/chat-logs/")
        self.assertEqual(chat_list.status_code, 200)
        self.assertEqual(chat_list.data["results"][0]["question"], "How can I track my order?")

    def test_only_admin_can_manage_product_gallery_image_urls(self):
        self.client.force_authenticate(self.user)
        denied = self.client.post(
            "/api/product-images/",
            {"product": self.product.id, "image_url": "https://images.example/item.jpg"},
            format="json",
        )
        self.assertEqual(denied.status_code, 403)

        self.client.force_authenticate(self.admin)
        created = self.client.post(
            "/api/product-images/",
            {
                "product": self.product.id,
                "image_url": "https://images.example/item.jpg",
                "alt_text": "Product package",
                "sort_order": 0,
            },
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        self.assertEqual(ProductImage.objects.get(product=self.product).image_url, "https://images.example/item.jpg")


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

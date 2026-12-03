import json
from decimal import Decimal
from io import BytesIO, StringIO
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from django.core import mail
from django.core.management import call_command
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from .ai_services import chatbot_reply
from .email_service import (send_abandoned_cart_email, send_newsletter_unsubscribe_email,
                            send_order_payment_ready_email, send_order_status_email,
                            send_prescription_review_email, send_registration_otp_email)
from .models import (Cart, CartItem, Category, ChatLog, NewsletterSubscriber, Order,
                     OrderItem, PaymentTransaction, Prescription, Product, ProductImage,
                     SiteContentCMS, User)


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
            total_amount=Decimal("52.50"),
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
            (Order.Status.PROCESSING, "preparing your order"),
            (Order.Status.SHIPPED, "handed to the courier"),
            (Order.Status.OUT_FOR_DELIVERY, "out for delivery today"),
            (Order.Status.DELIVERED, "has been delivered"),
            (Order.Status.CANCELLED, "has been cancelled"),
            (Order.Status.DELAYED, "delivery is delayed"),
        ):
            with self.subTest(status=status):
                send_order_status_email(self.order, status)
                self.assertIn(expected, send.call_args.args[2])

    @override_settings(FRONTEND_URL="https://shop.example")
    @patch("core.email_service._send")
    def test_prescription_approval_email_links_to_payable_orders(self, send):
        send_order_payment_ready_email(self.order)

        subject, recipient, text, html = send.call_args.args
        self.assertIn("Prescription approved", subject)
        self.assertEqual(recipient, self.order.user.email)
        self.assertIn("Pay now", text)
        self.assertIn("https://shop.example/account?tab=orders", html)
        self.assertIn("₹52.50", html)

    @override_settings(FRONTEND_URL="https://shop.example")
    @patch("core.email_service._send")
    def test_prescription_rejection_email_includes_note_and_reupload_link(self, send):
        prescription = SimpleNamespace(
            user=SimpleNamespace(email="customer@example.com"),
            pharmacist_notes="Image is unreadable",
        )
        send_prescription_review_email(prescription, False, [self.order.order_number])

        subject, recipient, text, html = send.call_args.args
        self.assertIn("not approved", subject)
        self.assertEqual(recipient, prescription.user.email)
        self.assertIn("Image is unreadable", text)
        self.assertIn(self.order.order_number, text)
        self.assertIn("https://shop.example/account?tab=prescriptions", html)

    @patch("core.email_service._send")
    def test_unsubscribe_confirmation_has_clear_message(self, send):
        subscriber = SimpleNamespace(email="customer@example.com")
        send_newsletter_unsubscribe_email(subscriber)

        subject, recipient, text, html = send.call_args.args
        self.assertIn("unsubscribed", subject.lower())
        self.assertEqual(recipient, subscriber.email)
        self.assertIn("unsubscribed from Hane Pharmacy newsletter", text)
        self.assertIn("Unsubscription confirmed", html)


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

    def test_seed_imports_100_sourced_personal_care_items_as_demo_only(self):
        call_command("seed_data", stdout=StringIO())

        imported = Product.objects.filter(sku__startswith="OBF-")
        self.assertEqual(imported.count(), 100)
        self.assertEqual(
            imported.filter(is_demo=True, stock_quantity=0, product_type=Product.ProductType.WELLNESS).count(),
            100,
        )
        self.assertEqual(imported.exclude(source_url="").exclude(image_license="").count(), 100)
        self.assertEqual(imported.filter(image_url__startswith="/products/obf-").count(), 100)

    def test_demo_product_cannot_be_added_to_cart_or_checked_out(self):
        self.product.stock_quantity = 2
        self.product.is_demo = True
        self.product.save(update_fields=["stock_quantity", "is_demo", "updated_at"])
        self.client.force_authenticate(self.user)

        add_to_cart = self.client.post(
            "/api/cart/",
            {"product_id": self.product.id, "quantity": 1},
            format="json",
        )
        self.assertEqual(add_to_cart.status_code, 400)
        self.assertIn("demo catalog listing", add_to_cart.data["detail"])
        self.assertFalse(CartItem.objects.filter(product=self.product).exists())

        cart = Cart.objects.get(user=self.user)
        CartItem.objects.create(cart=cart, product=self.product, quantity=1)
        checkout = self.client.post("/api/orders/", {}, format="json")

        self.assertEqual(checkout.status_code, 400)
        self.assertIn("demo catalog listing", checkout.data["detail"])
        self.assertEqual(Order.objects.count(), 0)

    def test_inactive_product_is_hidden_from_public_detail_route(self):
        self.product.is_active = False
        self.product.save(update_fields=["is_active", "updated_at"])

        response = self.client.get(f"/api/products/{self.product.slug}/")

        self.assertEqual(response.status_code, 404)

    @patch("core.views.send_newsletter_welcome_email")
    def test_subscribe_sends_welcome_email(self, send_welcome):
        response = self.client.post(
            "/api/newsletter/subscribe/",
            {"email": self.user.email},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        send_welcome.assert_called_once()
        self.assertEqual(send_welcome.call_args.args[0].email, self.user.email)

    @patch("core.views.send_newsletter_unsubscribe_email")
    def test_unsubscribe_sends_one_confirmation_only_on_active_transition(self, send_unsubscribe):
        subscriber = NewsletterSubscriber.objects.create(email="subscriber@example.com")
        url = f"/api/newsletter/unsubscribe/{subscriber.unsubscribe_token}/"

        first = self.client.get(url)
        second = self.client.get(url)

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        subscriber.refresh_from_db()
        self.assertFalse(subscriber.is_active)
        send_unsubscribe.assert_called_once()

    @patch("core.views.parse_prescription", return_value={"ocr_text": "", "matches": []})
    def test_prescription_upload_persists_image_and_limits_access(self, parse):
        from PIL import Image

        image_buffer = BytesIO()
        Image.new("RGB", (2, 2), color="white").save(image_buffer, format="PNG")
        image = SimpleUploadedFile("prescription.png", image_buffer.getvalue(), content_type="image/png")
        self.client.force_authenticate(self.user)

        with TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                response = self.client.post("/api/prescriptions/", {"image": image}, format="multipart")

        self.assertEqual(response.status_code, 201)
        parse.assert_called_once_with(image_buffer.getvalue())
        self.assertNotIn("image", response.data)
        url = f"/api/prescriptions/{response.data['id']}/image/"
        preview = self.client.get(url)
        self.assertEqual(preview.status_code, 200)
        self.assertEqual(preview.content, image_buffer.getvalue())
        self.assertEqual(preview["Content-Type"], "image/png")
        self.assertEqual(preview["Cache-Control"], "private, no-store")
        self.client.force_authenticate(User.objects.create_user(email="other@example.com"))
        self.assertEqual(self.client.get(url).status_code, 404)

    @patch("core.views.PrescriptionSerializer.save", side_effect=OSError("storage unavailable"))
    def test_prescription_storage_failure_logs_traceback(self, _save):
        from PIL import Image

        image_buffer = BytesIO()
        Image.new("RGB", (2, 2), color="white").save(image_buffer, format="PNG")
        image = SimpleUploadedFile("prescription.png", image_buffer.getvalue(), content_type="image/png")
        self.client.force_authenticate(self.user)
        self.client.raise_request_exception = False

        with self.assertLogs("core.views", level="ERROR") as captured:
            response = self.client.post("/api/prescriptions/", {"image": image}, format="multipart")

        self.assertEqual(response.status_code, 500)
        self.assertIn("Prescription file storage failed", captured.output[0])
        self.assertTrue(any("Traceback" in line for line in captured.output))

    @patch("pytesseract.image_to_string", side_effect=RuntimeError("OCR timed out"))
    def test_prescription_upload_completes_when_ocr_times_out(self, image_to_string):
        from PIL import Image

        image_buffer = BytesIO()
        Image.new("RGB", (2, 2), color="white").save(image_buffer, format="PNG")
        image = SimpleUploadedFile("prescription.png", image_buffer.getvalue(), content_type="image/png")
        self.client.force_authenticate(self.user)

        with TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                response = self.client.post("/api/prescriptions/", {"image": image}, format="multipart")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], "pending")
        image_to_string.assert_called_once()
        self.assertEqual(image_to_string.call_args.kwargs["timeout"], 10)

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
        category = Category.objects.create(name="Legacy demo")
        legacy = Product.objects.create(
            name="DEMO legacy product",
            sku="HANE-001",
            category=category,
            description="Legacy demo catalog item",
            price=Decimal("100.00"),
            mrp=Decimal("100.00"),
            stock_quantity=12,
            image_url="/products/hane-001.svg",
        )
        copy = SiteContentCMS.objects.create(
            key="site-copy",
            page="global",
            data={
                "search": {"placeholder": "Search medicines, wellness & more"},
                "shop": {
                    "title": "Medicines & wellness essentials",
                    "description": "Explore our catalog with clear pricing, stock, and prescription labels.",
                    "search_placeholder": "Search medicine, salt, brand or wellness care",
                },
                "home": {
                    "trust_products_title": "Authentic products",
                    "trust_products_body": "Trusted brand catalog",
                    "featured_title": "Featured care picks",
                    "custom_text": "Keep this admin-edited text.",
                },
            },
        )
        output = StringIO()
        call_command("seed_data", stdout=output)

        self.assertFalse(User.objects.filter(email="admin@hanepharmacy.test").exists())
        self.assertNotIn("HaneDemo@123", output.getvalue())
        legacy.refresh_from_db()
        self.assertFalse(legacy.is_active)
        self.assertTrue(legacy.is_demo)
        self.assertEqual(legacy.stock_quantity, 0)
        self.assertEqual(Product.objects.filter(sku__startswith="OBF-").count(), 100)
        copy.refresh_from_db()
        self.assertEqual(copy.data["home"]["featured_title"], "Featured care picks")
        self.assertEqual(copy.data["home"]["custom_text"], "Keep this admin-edited text.")
        self.assertEqual(copy.data["home"]["trust_products_title"], "Sourced catalog entries")
        self.assertEqual(copy.data["shop"]["title"], "Personal-care & wellness essentials")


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

    def test_cash_on_delivery_can_ship_unpaid_and_requires_explicit_payment_at_delivery(self):
        self.product.product_type = Product.ProductType.OTC
        self.product.save(update_fields=["product_type"])
        payload = {"shipping_address": self.address, "payment_method": "cash_on_delivery"}
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post("/api/orders/", payload, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["payment_method"], "cash_on_delivery")
        self.assertEqual(response.data["payment_status"], "pending")
        self.assertIsNone(response.data["payment_collected_at"])
        self.assertIn("Cash on delivery", mail.outbox[-1].body)
        order_id = response.data["id"]
        number = response.data["order_number"]
        url = f"/api/orders/{order_id}/"

        with patch("razorpay.Client") as provider:
            result = self.client.post("/api/payments/create-order/", {"order_number": number}, format="json")
        self.assertEqual(result.status_code, 400)
        provider.assert_not_called()
        delivery = {"status": "delivered", "confirm_cash_collected": True}
        self.assertEqual(self.client.patch(url, delivery, format="json").status_code, 403)
        self.client.force_authenticate(self.admin)
        for stage in ("processing", "shipped", "out_for_delivery"):
            with self.captureOnCommitCallbacks(execute=True):
                update = self.client.patch(url, {"status": stage}, format="json")
            self.assertEqual(update.status_code, 200, update.data)
            self.assertEqual(update.data["payment_status"], "pending")
            self.assertIn("Cash due at delivery", mail.outbox[-1].body)

        self.assertEqual(self.client.patch(url, {"status": "delivered"}, format="json").status_code, 400)
        self.assertFalse(PaymentTransaction.objects.filter(order_id=order_id).exists())
        self.assertIsNone(Order.objects.get(pk=order_id).delivered_at)
        with self.captureOnCommitCallbacks(execute=True):
            delivered = self.client.patch(url, delivery, format="json")
        self.assertEqual(delivered.status_code, 200, delivered.data)
        self.assertEqual(delivered.data["payment_status"], "paid")
        self.assertIsNotNone(delivered.data["payment_collected_at"])
        self.assertEqual(PaymentTransaction.objects.get(order_id=order_id).method, "cash_on_delivery")
        self.assertIn("Cash payment received", mail.outbox[-1].subject)
        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            self.assertEqual(self.client.patch(url, delivery, format="json").status_code, 200)
        self.assertFalse(callbacks)
        self.assertEqual(PaymentTransaction.objects.filter(order_id=order_id).count(), 1)

    def test_cash_on_delivery_requires_pharmacist_order_review_for_rx_fulfilment(self):
        prescription = Prescription.objects.create(user=self.user, image="prescriptions/fixture.jpg")
        response = self.client.post("/api/orders/", {
            "shipping_address": self.address,
            "payment_method": "cash_on_delivery",
            "prescription_id": prescription.pk,
        }, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["status"], Order.Status.PENDING_RX)
        url = f"/api/orders/{response.data['id']}/"
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.patch(url, {"status": "processing"}, format="json").status_code, 400)
        with self.captureOnCommitCallbacks(execute=True):
            approved = self.client.post(f"{url}approve_prescription/", {"approve_image": True}, format="json")
        self.assertEqual(approved.status_code, 200, approved.data)
        self.assertIn("due when it is delivered", mail.outbox[-1].body)
        started = self.client.patch(url, {"status": "processing"}, format="json")
        self.assertEqual(started.status_code, 200, started.data)
        self.assertEqual(started.data["payment_status"], "pending")

    def test_razorpay_orders_keep_default_and_can_only_ship_after_confirmed_payment(self):
        self.product.product_type = Product.ProductType.OTC
        self.product.save(update_fields=["product_type"])
        response = self.client.post("/api/orders/", {"shipping_address": self.address}, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["payment_method"], "razorpay")
        self.assertEqual(response.data["payment_status"], "pending")
        order_id = response.data["id"]
        url = f"/api/orders/{order_id}/"
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.patch(url, {"status": "shipped"}, format="json").status_code, 400)
        self.assertEqual(self.client.patch(url, {"status": "delivered", "confirm_cash_collected": True}, format="json").status_code, 400)
        order = Order.objects.get(pk=order_id)
        PaymentTransaction.objects.create(order=order, amount=order.total_amount, status=PaymentTransaction.Status.SUCCESS)
        shipping = self.client.patch(url, {"status": "shipped"}, format="json")
        self.assertEqual(shipping.status_code, 200, shipping.data)
        self.assertEqual(shipping.data["payment_status"], "paid")
        self.assertIsNone(shipping.data["payment_collected_at"])
        self.assertEqual(self.client.get(url).data["payment_status"], "paid")

    @override_settings(RAZORPAY_KEY_ID="rzp_test_fixture", RAZORPAY_KEY_SECRET="synthetic-test-secret")
    @patch("razorpay.Client")
    def test_test_mode_order_opens_after_approval_and_verifies_one_capture(self, razorpay_client):
        self.product.sku = Product.TEST_RX_SKU
        self.product.save(update_fields=["sku"])
        prescription = Prescription.objects.create(user=self.user, image="prescriptions/fixture.jpg", status="approved")
        result = self.client.post("/api/orders/", {"shipping_address": self.address, "prescription_id": prescription.pk}, format="json")
        self.assertEqual(result.status_code, 201)
        order_id, number = result.data["id"], result.data["order_number"]
        create_url = "/api/payments/create-order/"
        self.assertEqual(self.client.post(create_url, {"order_number": number}, format="json").status_code, 400)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.post(f"/api/orders/{order_id}/approve_prescription/").status_code, 200)
        self.client.force_authenticate(self.user)

        provider = razorpay_client.return_value
        provider.order.create.return_value = {"id": "order_fixture"}
        first = self.client.post(create_url, {"order_number": number}, format="json")
        retry = self.client.post(create_url, {"order_number": number}, format="json")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.data, retry.data)
        provider.order.create.assert_called_once()

        provider.payment.fetch.return_value = {"status": "authorized", "order_id": "order_fixture", "amount": first.data["amount"], "currency": "INR", "method": "card"}
        callback = {"razorpay_order_id": "order_fixture", "razorpay_payment_id": "pay_fixture", "razorpay_signature": "fixture-signature"}
        verify_url = "/api/payments/verify/"
        self.assertEqual(self.client.post(verify_url, callback, format="json").status_code, 409)
        provider.payment.fetch.return_value["status"] = "captured"
        with self.captureOnCommitCallbacks() as callbacks:
            self.assertEqual(self.client.post(verify_url, callback, format="json").status_code, 200)
            self.assertEqual(self.client.post(verify_url, callback, format="json").status_code, 200)
        self.assertEqual(len(callbacks), 1)
        self.assertEqual(PaymentTransaction.objects.get(order_id=order_id).status, PaymentTransaction.Status.SUCCESS)

    def test_review_queue_can_approve_image_and_release_exact_order(self):
        prescription = Prescription.objects.create(user=self.user, image="prescriptions/fixture.jpg")
        payload = {"shipping_address": self.address, "prescription_id": prescription.pk}
        with self.captureOnCommitCallbacks(execute=True):
            result = self.client.post("/api/orders/", payload, format="json")
        self.assertEqual(result.status_code, 201)
        self.assertIn("confirmed", mail.outbox[-1].subject.lower())
        order_id = result.data["id"]
        url = f"/api/orders/{order_id}/approve_prescription/"
        self.assertEqual(self.client.post(url, {"approve_image": True}, format="json").status_code, 403)

        self.client.force_authenticate(self.admin)
        queue = self.client.get("/api/orders/?awaiting_rx=true")
        self.assertEqual([order["id"] for order in queue.data["results"]], [order_id])
        with self.captureOnCommitCallbacks(execute=True):
            approved = self.client.post(url, {"approve_image": True}, format="json")
        self.assertEqual(approved.status_code, 200, approved.data)
        self.assertEqual(approved.data["status"], Order.Status.PLACED)
        self.assertIsNotNone(approved.data["pharmacist_approved_at"])
        prescription.refresh_from_db()
        self.assertEqual(prescription.status, Prescription.Status.APPROVED)
        self.assertEqual(prescription.reviewed_by, self.admin)
        self.assertIn("payment ready", mail.outbox[-1].subject.lower())
        self.assertEqual(mail.outbox[-1].to, [self.user.email])

        order = Order.objects.get(pk=order_id)
        with self.captureOnCommitCallbacks(execute=True):
            PaymentTransaction.objects.create(order=order, amount=order.total_amount, status=PaymentTransaction.Status.SUCCESS)
        self.assertIn("payment received", mail.outbox[-1].subject.lower())

        for delivery_status in (Order.Status.PROCESSING, Order.Status.SHIPPED, Order.Status.DELAYED, Order.Status.OUT_FOR_DELIVERY, Order.Status.DELIVERED):
            with self.subTest(delivery_status=delivery_status):
                count = len(mail.outbox)
                update = {"status": delivery_status, "tracking_url": "https://courier.example/fixture"}
                with self.captureOnCommitCallbacks(execute=True):
                    response = self.client.patch(f"/api/orders/{order_id}/", update, format="json")
                    self.client.patch(f"/api/orders/{order_id}/", update, format="json")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(len(mail.outbox), count + 1)
                self.assertIn(delivery_status.label, mail.outbox[-1].subject)
                self.assertIn(order.order_number, mail.outbox[-1].body)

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

    def test_rejected_prescription_cancels_pending_order_restores_stock_and_emails(self):
        prescription = Prescription.objects.create(user=self.user, image="prescriptions/rejected.jpg")
        self.product.stock_quantity = 1
        self.product.save(update_fields=["stock_quantity", "updated_at"])
        order = Order.objects.create(
            user=self.user,
            shipping_address=self.address,
            prescription=prescription,
            status=Order.Status.PENDING_RX,
            subtotal=Decimal("50.00"),
            tax_amount=Decimal("0.00"),
            shipping_amount=Decimal("49.00"),
            total_amount=Decimal("99.00"),
            rx_approval_required=True,
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            sku=self.product.sku,
            unit_price=self.product.price,
            quantity=1,
            subtotal=self.product.price,
        )
        self.client.force_authenticate(self.admin)

        with patch("core.views.send_prescription_review_email") as send_review:
            with patch("core.signals.send_order_status_email") as send_status:
                with self.captureOnCommitCallbacks(execute=True):
                    response = self.client.post(
                        f"/api/prescriptions/{prescription.id}/review/",
                        {"status": Prescription.Status.REJECTED, "pharmacist_notes": "Image is unreadable"},
                        format="json",
                    )

        self.assertEqual(response.status_code, 200)
        order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(order.status, Order.Status.CANCELLED)
        self.assertTrue(order.status_note.startswith("Prescription rejected:"))
        self.assertEqual(self.product.stock_quantity, 2)
        send_review.assert_called_once_with(prescription, False, [order.order_number])
        send_status.assert_not_called()

    def test_approved_prescription_emails_result(self):
        prescription = Prescription.objects.create(user=self.user, image="prescriptions/approved.jpg")
        self.client.force_authenticate(self.admin)

        with patch("core.views.send_prescription_review_email") as send_review:
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(
                    f"/api/prescriptions/{prescription.id}/review/",
                    {"status": Prescription.Status.APPROVED, "pharmacist_notes": "Valid image"},
                    format="json",
                )

        self.assertEqual(response.status_code, 200)
        prescription.refresh_from_db()
        self.assertEqual(prescription.status, Prescription.Status.APPROVED)
        send_review.assert_called_once_with(prescription, True, [])

    def test_approved_rx_order_sends_payment_ready_email(self):
        prescription = Prescription.objects.create(
            user=self.user,
            image="prescriptions/approved.jpg",
            status=Prescription.Status.APPROVED,
        )
        order = Order.objects.create(
            user=self.user,
            shipping_address=self.address,
            prescription=prescription,
            status=Order.Status.PENDING_RX,
            subtotal=Decimal("50.00"),
            tax_amount=Decimal("0.00"),
            shipping_amount=Decimal("49.00"),
            total_amount=Decimal("99.00"),
            rx_approval_required=True,
        )
        self.client.force_authenticate(self.admin)

        with patch("core.signals.send_order_payment_ready_email") as send_payment_ready:
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(f"/api/orders/{order.id}/approve_prescription/", {}, format="json")

        self.assertEqual(response.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.PLACED)
        self.assertIsNotNone(order.pharmacist_approved_at)
        send_payment_ready.assert_called_once_with(order)

    @patch("core.signals.send_order_status_email")
    def test_staff_order_status_changes_queue_customer_email(self, send_status):
        self.client.force_authenticate(self.admin)
        for status_value in (
            Order.Status.PROCESSING,
            Order.Status.SHIPPED,
            Order.Status.OUT_FOR_DELIVERY,
            Order.Status.DELIVERED,
            Order.Status.DELAYED,
            Order.Status.CANCELLED,
        ):
            order = Order.objects.create(
                user=self.user,
                shipping_address=self.address,
                status=Order.Status.PLACED,
                subtotal=Decimal("50.00"),
                tax_amount=Decimal("2.50"),
                shipping_amount=Decimal("0.00"),
                total_amount=Decimal("52.50"),
            )
            PaymentTransaction.objects.create(
                order=order,
                amount=order.total_amount,
                status=PaymentTransaction.Status.SUCCESS,
            )
            send_status.reset_mock()

            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.patch(
                    f"/api/orders/{order.id}/",
                    {
                        "status": status_value,
                        "tracking_number": "TRACK-123",
                        "tracking_url": "https://courier.example/track/123",
                        "status_note": "Updated by the pharmacy team.",
                    },
                    format="json",
                )

            self.assertEqual(response.status_code, 200, response.data)
            send_status.assert_called_once()
            self.assertEqual(send_status.call_args.args[1], status_value)
            self.assertEqual(response.data["tracking_url"], "https://courier.example/track/123")

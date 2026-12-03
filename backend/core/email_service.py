"""Centralised Brevo-backed transactional and marketing email service."""
import json
import logging
from email.utils import parseaddr
from html import escape
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.utils import timezone

logger = logging.getLogger(__name__)


def _money(value):
    return f"₹{float(value):,.2f}"


def _send(subject, recipient, text, html):
    """Send email without allowing a delivery failure to break an order flow."""
    try:
        if settings.BREVO_API_KEY:
            sender_name, sender_email = parseaddr(settings.DEFAULT_FROM_EMAIL)
            payload = {
                "sender": {"name": sender_name or "Hane Pharmacy", "email": sender_email},
                "to": [{"email": recipient}],
                "subject": subject,
                "textContent": text,
                "htmlContent": html,
            }
            request = Request(
                "https://api.brevo.com/v3/smtp/email",
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "accept": "application/json",
                    "api-key": settings.BREVO_API_KEY,
                    "content-type": "application/json",
                },
                method="POST",
            )
            with urlopen(request, timeout=15) as response:
                return response.status in (200, 201, 202)

        message = EmailMultiAlternatives(subject, text, settings.DEFAULT_FROM_EMAIL, [recipient])
        message.attach_alternative(html, "text/html")
        message.send(fail_silently=False)
        return True
    except Exception:
        logger.exception("Could not deliver %s email to %s", subject, recipient)
        return False


def _layout(title, body, preview=""):
    return f"""<!doctype html><html><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">
    <style>body{{margin:0;background:#f5fbfa;color:#0f172a;font-family:Arial,sans-serif}}.wrap{{max-width:640px;margin:24px auto;background:white;border-radius:18px;overflow:hidden;box-shadow:0 8px 28px #0f766e18}}.head{{background:linear-gradient(115deg,#0f766e,#15803d);padding:28px 34px;color:white}}.brand{{font-weight:800;font-size:22px}}.body{{padding:30px 34px;line-height:1.6}}.button{{display:inline-block;background:#0f766e;color:#fff!important;padding:12px 20px;border-radius:10px;text-decoration:none;font-weight:bold}}.card{{background:#ecfdf5;border-radius:12px;padding:16px;margin:18px 0}}table{{border-collapse:collapse;width:100%;font-size:13px}}th{{background:#e0f2fe;text-align:left}}th,td{{padding:9px;border-bottom:1px solid #e2e8f0}}.foot{{padding:18px 34px;color:#64748b;font-size:12px;background:#f8fafc}}@media(max-width:520px){{.body,.head,.foot{{padding:22px}}}}</style></head><body>
    <span style=\"display:none;max-height:0;overflow:hidden\">{escape(preview)}</span><div class=\"wrap\"><div class=\"head\"><div class=\"brand\">✚ Hane Pharmacy</div><div>Your health, thoughtfully delivered.</div></div><main class=\"body\"><h1 style=\"font-size:23px\">{escape(title)}</h1>{body}</main><footer class=\"foot\">Hane Pharmacy · Medicines and wellness products. For medical emergencies, contact a doctor or local emergency service.</footer></div></body></html>"""


def send_registration_otp_email(email, otp_code):
    text = f"Your Hane Pharmacy registration code is {otp_code}. It expires in 10 minutes."
    body = f"<p>Use this secure verification code to finish creating your account:</p><div class=\"card\" style=\"font-size:30px;font-weight:800;letter-spacing:8px;text-align:center\">{escape(otp_code)}</div><p>This code expires in <strong>10 minutes</strong>. Never share it with anyone.</p>"
    return _send("Your Hane Pharmacy verification code", email, text, _layout("Verify your email", body, text))


def send_password_reset_otp_email(email, otp_code):
    text = f"Your Hane Pharmacy password-reset code is {otp_code}. It expires in 10 minutes."
    body = f"<p>We received a request to reset your password. Enter this code in the app:</p><div class=\"card\" style=\"font-size:30px;font-weight:800;letter-spacing:8px;text-align:center\">{escape(otp_code)}</div><p>If you did not request this, you can safely ignore this email.</p>"
    return _send("Reset your Hane Pharmacy password", email, text, _layout("Password reset", body, text))


def send_welcome_email(user):
    name = escape(user.first_name or "there")
    body = f"<p>Welcome, <strong>{name}</strong>! Your email has been verified and your Hane Pharmacy account is ready.</p><p>Explore trusted medicines, wellness essentials, prescription review, and helpful refill reminders.</p><p><a class=\"button\" href=\"{settings.FRONTEND_URL}/shop\">Explore the pharmacy</a></p>"
    return _send("Welcome to Hane Pharmacy", user.email, "Welcome to Hane Pharmacy. Your account is ready.", _layout("Welcome to better care", body))


def _order_rows(order):
    rows = "".join(f"<tr><td>{escape(item.product_name)}</td><td>{item.quantity}</td><td>{_money(item.unit_price)}</td><td>{_money(item.subtotal)}</td></tr>" for item in order.items.all())
    return f"<table><thead><tr><th>Medicine</th><th>Qty</th><th>Unit price</th><th>Subtotal</th></tr></thead><tbody>{rows}</tbody></table>"


def send_order_confirmation_email(order):
    rx_note = "<p class=\"card\"><strong>Prescription note:</strong> Your prescription-only medicines will be dispatched after a licensed pharmacist approves the uploaded prescription.</p>" if order.rx_approval_required else ""
    address = order.shipping_address
    payment_note = f"Cash on delivery. {_money(order.total_amount)} is due when your order arrives." if order.is_cash_on_delivery else "Payment method: Razorpay."
    body = f"<p>Thank you for choosing Hane Pharmacy. We have received order <strong>{escape(order.order_number)}</strong>.</p>{_order_rows(order)}<div class=\"card\"><strong>Tax:</strong> {_money(order.tax_amount)}<br><strong>Shipping:</strong> {_money(order.shipping_amount)}<br><strong>Grand total:</strong> {_money(order.total_amount)}<br>{escape(payment_note)}</div><p><strong>Delivering to:</strong><br>{escape(address.get('full_name', ''))}<br>{escape(address.get('line1', ''))}, {escape(address.get('city', ''))} {escape(address.get('postal_code', ''))}</p>{rx_note}<p><a class=\"button\" href=\"{settings.FRONTEND_URL}/track-order?order_id={order.order_number}\">Track order</a></p>"
    return _send(f"Order {order.order_number} confirmed", order.user.email, f"Order {order.order_number} confirmed. Total: {_money(order.total_amount)}. {payment_note}", _layout("Your order is confirmed", body))


def send_prescription_review_email(prescription, approved, order_numbers=()):
    pharmacist_notes = (prescription.pharmacist_notes or "").strip()
    note = escape(pharmacist_notes or "No additional notes were provided.")
    orders = ", ".join(escape(number) for number in order_numbers)
    if approved:
        title = "Your prescription was approved"
        message = "A Hane pharmacist approved your uploaded prescription."
        if orders:
            message += f" Associated order(s) {orders} still need final review before checkout can continue."
        text = f"Your prescription was approved. {message}"
    else:
        title = "Your prescription was not approved"
        message = "Please upload a clear, current prescription image and place a new order."
        if orders:
            message += f" Pending order(s) {orders} were cancelled and reserved stock was released."
        text = f"Your prescription was not approved. {message} Pharmacist note: {pharmacist_notes or 'No additional notes were provided.'}"
    body = (
        f"<p>{escape(message)}</p><div class=\"card\"><strong>Pharmacist note:</strong> {note}</div>"
        f"<p><a class=\"button\" href=\"{settings.FRONTEND_URL}/account?tab=prescriptions\">Manage prescriptions</a></p>"
    )
    return _send(
        title,
        prescription.user.email,
        text,
        _layout(title, body),
    )


def send_order_payment_ready_email(order):
    if getattr(order, "is_cash_on_delivery", False):
        tracking_url = f"{settings.FRONTEND_URL}/track-order?order_id={order.order_number}"
        message = f"A Hane pharmacist approved order {order.order_number}. {_money(order.total_amount)} is due when it is delivered."
        body = f'<p>{escape(message)}</p><p><a class="button" href="{escape(tracking_url)}">Track order</a></p>'
        return _send(f"Prescription approved for {order.order_number}", order.user.email, f"{message} {tracking_url}", _layout("Your prescription was approved", body))

    orders_url = f"{settings.FRONTEND_URL}/account?tab=orders"
    text = (
        f"A Hane pharmacist approved order {order.order_number}. "
        f"Sign in and select Pay now to complete your {_money(order.total_amount)} payment: {orders_url}"
    )
    body = (
        f"<p>A pharmacist approved the prescription for order <strong>{escape(order.order_number)}</strong>.</p>"
        f"<div class=\"card\"><strong>Amount due:</strong> {_money(order.total_amount)}</div>"
        "<p>Sign in to Hane Pharmacy and select <strong>Pay now</strong> on this order to open secure Razorpay Checkout.</p>"
        f"<p><a class=\"button\" href=\"{orders_url}\">Complete payment</a></p>"
    )
    return _send(
        f"Prescription approved — payment ready for {order.order_number}",
        order.user.email,
        text,
        _layout("Your prescription was approved", body),
    )


def send_payment_confirmation_email(order, payment):
    if order.is_cash_on_delivery:
        amount = _money(payment.amount)
        message = f"We received {amount} in cash on delivery for order {order.order_number}."
        return _send(f"Cash payment received for {order.order_number}", order.user.email, message, _layout("Cash payment confirmed", f"<p>{escape(message)}</p>"))

    body = f"<p>Your payment for <strong>{escape(order.order_number)}</strong> was received securely.</p><div class=\"card\"><strong>Razorpay payment ID:</strong> {escape(payment.razorpay_payment_id)}<br><strong>Razorpay order ID:</strong> {escape(payment.razorpay_order_id or '')}<br><strong>Amount paid:</strong> {_money(payment.amount)}<br><strong>Method:</strong> {escape(payment.method or 'Razorpay')}<br><strong>Date:</strong> {timezone.localtime(payment.updated_at):%d %b %Y, %I:%M %p}</div>"
    return _send(f"Payment received for {order.order_number}", order.user.email, f"Payment {_money(payment.amount)} received for {order.order_number}.", _layout("Payment confirmed", body))


def send_order_status_email(order, status, note=""):
    display = dict(order.Status.choices).get(status, status.replace("_", " ").title())
    status_messages = {
        order.Status.PLACED: "Your order has been confirmed and is being prepared for processing.",
        order.Status.PROCESSING: "Our pharmacy team is carefully preparing your order.",
        order.Status.SHIPPED: "Great news! Your order has been handed to the courier and is on its way.",
        order.Status.OUT_FOR_DELIVERY: "Your order is out for delivery today — keep an eye out!",
        order.Status.DELIVERED: "Your order has been delivered. We hope everything arrived safely. Thank you for choosing Hane Pharmacy.",
        order.Status.CANCELLED: "Your order has been cancelled.",
        order.Status.DELAYED: "Your delivery is delayed. We are working to get it to you as soon as possible.",
    }
    # Status-specific icon and colour
    status_config = {
        order.Status.PLACED: ("✅", "#087169"),
        order.Status.PROCESSING: ("⚙️", "#0369a1"),
        order.Status.SHIPPED: ("📦", "#0369a1"),
        order.Status.OUT_FOR_DELIVERY: ("🚚", "#a16207"),
        order.Status.DELIVERED: ("🎉", "#15803d"),
        order.Status.CANCELLED: ("❌", "#be123c"),
        order.Status.DELAYED: ("⏳", "#a16207"),
    }
    icon, colour = status_config.get(status, ("📋", "#334155"))
    extra = ""
    if status == order.Status.CANCELLED:
        extra = "<p class=\"card\">This order has been cancelled. If a successful payment needs a refund, our team will contact you with the next steps.</p>"
    elif status == order.Status.DELAYED:
        extra = "<p class=\"card\">We are sorry this delivery is delayed. We are working to get it to you as soon as possible.</p>"
    elif status not in (order.Status.CANCELLED, order.Status.PENDING_RX) and order.tracking_url:
        extra = f"<p><a class=\"button\" href=\"{escape(order.tracking_url)}\">Open courier tracking</a></p>"
    message = status_messages.get(status, f"Your order status is now {display}.")
    payment_note = ""
    if getattr(order, "is_cash_on_delivery", False) and status != order.Status.CANCELLED:
        if order.payment_collected_at:
            payment_note = f"Cash payment received: {_money(order.total_amount)}."
        else:
            payment_note = f"Cash due at delivery: {_money(order.total_amount)}."
    # Build a visual status badge
    badge = f'<div style="display:inline-block;background:{colour};color:#fff;padding:5px 14px;border-radius:99px;font-size:14px;font-weight:bold;margin:12px 0">{icon} {escape(display)}</div>'
    body = (
        f"<p>Your order <strong>{escape(order.order_number)}</strong> has been updated.</p>"
        f"{badge}"
        f"<p>{escape(message)}</p>"
        f"{f'<p>{escape(payment_note)}</p>' if payment_note else ''}"
        f"{f'<p class=\"card\">{escape(note)}</p>' if note else ''}"
        f"{extra}"
        f"<p><a class=\"button\" href=\"{settings.FRONTEND_URL}/track-order?order_id={escape(order.order_number)}\">View order tracking</a></p>"
    )
    text = f"Order {order.order_number}: {display}. {message} {payment_note} {note} Track your order: {settings.FRONTEND_URL}/track-order?order_id={order.order_number}"
    return _send(f"Order {order.order_number}: {display}", order.user.email, text, _layout("Order update", body))


def send_newsletter_welcome_email(subscriber):
    url = f"{settings.FRONTEND_URL}/unsubscribe/{subscriber.unsubscribe_token}"
    body = f"<p>Thanks for subscribing to Hane Pharmacy updates. We’ll share practical wellness tips, new arrivals, and honest offers—never daily clutter.</p><p><a class=\"button\" href=\"{settings.FRONTEND_URL}/shop\">See current offers</a></p><p style=\"font-size:12px;color:#64748b\">Prefer not to receive these emails? <a href=\"{url}\">Unsubscribe with one click</a>.</p>"
    return _send("You’re subscribed to Hane Pharmacy", subscriber.email, f"You’re subscribed. Unsubscribe: {url}", _layout("Thanks for subscribing", body))


def send_newsletter_unsubscribe_email(subscriber):
    body = "<p>Your email address has been removed from Hane Pharmacy newsletter updates. You will not receive further marketing emails unless you subscribe again.</p><p>You can continue browsing the Hane Pharmacy website at any time.</p>"
    return _send(
        "You have unsubscribed from Hane Pharmacy",
        subscriber.email,
        "You have been unsubscribed from Hane Pharmacy newsletter updates.",
        _layout("Unsubscription confirmed", body),
    )


def _abandoned_cart_image_url(product):
    image_url = product.image_url
    backend_image = False
    if not image_url and product.image:
        image_url = product.image.url
        backend_image = True
    if not image_url:
        return ""
    if image_url.startswith("/media/"):
        backend_image = True
    base_url = settings.BACKEND_PUBLIC_URL if backend_image else settings.FRONTEND_URL
    return urljoin(f"{base_url.rstrip('/')}/", image_url)


def send_abandoned_cart_email(cart):
    items = cart.items.select_related("product")
    rows = []
    for item in items:
        image_url = _abandoned_cart_image_url(item.product)
        image_html = f'<img src="{escape(image_url)}" width="45" alt="{escape(item.product.name)}">' if image_url else ""
        rows.append(f"<tr><td>{image_html}</td><td>{escape(item.product.name)}</td><td>{item.quantity}</td><td>{_money(item.product.price)}</td></tr>")
    rows_html = "".join(rows)
    checkout_url = f"{settings.FRONTEND_URL}/checkout"
    body = f"<p>Your Hane Pharmacy basket is still saved. Some items may have limited stock, so you can finish checkout whenever you’re ready.</p><table><thead><tr><th></th><th>Item</th><th>Qty</th><th>Price</th></tr></thead><tbody>{rows_html}</tbody></table><p><a class=\"button\" href=\"{checkout_url}\">Continue to checkout</a></p>"
    return _send("Your Hane Pharmacy cart is waiting", cart.user.email, f"You have {items.count()} item(s) saved. Continue checkout: {checkout_url}", _layout("Your care cart is saved", body))

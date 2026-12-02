"""Centralised Brevo-backed transactional and marketing email service."""
import logging
from html import escape

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.utils import timezone

logger = logging.getLogger(__name__)


def _money(value):
    return f"₹{float(value):,.2f}"


def _send(subject, recipient, text, html):
    """Send both plain-text and HTML alternatives and never break an order flow on SMTP failure."""
    try:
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
    body = f"<p>Thank you for choosing Hane Pharmacy. We have received order <strong>{escape(order.order_number)}</strong>.</p>{_order_rows(order)}<div class=\"card\"><strong>Tax:</strong> {_money(order.tax_amount)}<br><strong>Shipping:</strong> {_money(order.shipping_amount)}<br><strong>Grand total:</strong> {_money(order.total_amount)}</div><p><strong>Delivering to:</strong><br>{escape(address.get('full_name', ''))}<br>{escape(address.get('line1', ''))}, {escape(address.get('city', ''))} {escape(address.get('postal_code', ''))}</p>{rx_note}<p><a class=\"button\" href=\"{settings.FRONTEND_URL}/track-order?order_id={order.order_number}\">Track order</a></p>"
    return _send(f"Order {order.order_number} confirmed", order.user.email, f"Order {order.order_number} confirmed. Total: {_money(order.total_amount)}", _layout("Your order is confirmed", body))


def send_payment_confirmation_email(order, payment):
    body = f"<p>Your payment for <strong>{escape(order.order_number)}</strong> was received securely.</p><div class=\"card\"><strong>Razorpay payment ID:</strong> {escape(payment.razorpay_payment_id)}<br><strong>Razorpay order ID:</strong> {escape(payment.razorpay_order_id or '')}<br><strong>Amount paid:</strong> {_money(payment.amount)}<br><strong>Method:</strong> {escape(payment.method or 'Razorpay')}<br><strong>Date:</strong> {timezone.localtime(payment.updated_at):%d %b %Y, %I:%M %p}</div>"
    return _send(f"Payment received for {order.order_number}", order.user.email, f"Payment {_money(payment.amount)} received for {order.order_number}.", _layout("Payment confirmed", body))


def send_order_status_email(order, status, note=""):
    display = dict(order.Status.choices).get(status, status.replace("_", " ").title())
    extra = ""
    if status == order.Status.CANCELLED:
        extra = "<p class=\"card\">This order has been cancelled. If a successful payment needs a refund, our team will contact you with the next steps.</p>"
    elif status == order.Status.DELAYED:
        extra = "<p class=\"card\">We are sorry this delivery is delayed. We are working to get it to you as soon as possible.</p>"
    elif status == order.Status.SHIPPED and order.tracking_url:
        extra = f"<p><a class=\"button\" href=\"{escape(order.tracking_url)}\">Open courier tracking</a></p>"
    body = f"<p>Your order <strong>{escape(order.order_number)}</strong> is now <strong>{escape(display)}</strong>.</p>{f'<p>{escape(note)}</p>' if note else ''}{extra}<p><a class=\"button\" href=\"{settings.FRONTEND_URL}/track-order?order_id={order.order_number}\">View order tracking</a></p>"
    return _send(f"Order {order.order_number}: {display}", order.user.email, f"Your order is {display}. Track it at {settings.FRONTEND_URL}/track-order?order_id={order.order_number}", _layout("Order update", body))


def send_newsletter_welcome_email(subscriber):
    url = f"{settings.FRONTEND_URL}/unsubscribe/{subscriber.unsubscribe_token}"
    body = f"<p>Thanks for subscribing to Hane Pharmacy updates. We’ll share practical wellness tips, new arrivals, and honest offers—never daily clutter.</p><p><a class=\"button\" href=\"{settings.FRONTEND_URL}/shop\">See current offers</a></p><p style=\"font-size:12px;color:#64748b\">Prefer not to receive these emails? <a href=\"{url}\">Unsubscribe with one click</a>.</p>"
    return _send("You’re subscribed to Hane Pharmacy", subscriber.email, f"You’re subscribed. Unsubscribe: {url}", _layout("Thanks for subscribing", body))


def send_abandoned_cart_email(cart):
    items = cart.items.select_related("product")
    rows = "".join(f"<tr><td>{f'<img src={escape(item.product.image_url)} width=45 alt=\"\">' if item.product.image_url else ''}</td><td>{escape(item.product.name)}</td><td>{item.quantity}</td><td>{_money(item.product.price)}</td></tr>" for item in items)
    body = f"<p>Your Hane Pharmacy basket is still saved. Some items may have limited stock, so you can finish checkout whenever you’re ready.</p><table><thead><tr><th></th><th>Item</th><th>Qty</th><th>Price</th></tr></thead><tbody>{rows}</tbody></table><p><a class=\"button\" href=\"{settings.FRONTEND_URL}/cart\">Return to my cart</a></p>"
    return _send("Your Hane Pharmacy cart is waiting", cart.user.email, f"You have {items.count()} item(s) saved. Finish checkout: {settings.FRONTEND_URL}/cart", _layout("Your care cart is saved", body))

"""Safe, optional AI utilities. Deterministic database rules remain the source of truth."""
import logging
import re
from collections import Counter
from datetime import timedelta

from django.db.models import Count, Q, Sum
from django.utils import timezone

from .models import DrugInteraction, Product, SiteContentCMS

logger = logging.getLogger(__name__)

FAQ_STOP_WORDS = {
    "about", "are", "can", "do", "does", "for", "how", "i", "in", "is", "it",
    "me", "my", "of", "on", "the", "to", "what", "when", "where", "which",
    "with", "you", "your",
}


def _faq_answer(question):
    query_tokens = {
        word for word in re.findall(r"[a-z0-9]+", question.lower())
        if len(word) > 2 and word not in FAQ_STOP_WORDS
    }
    if len(query_tokens) < 2:
        return None

    content = SiteContentCMS.objects.filter(key="about-us", is_published=True).only("data").first()
    faqs = content.data.get("faqs", []) if content and isinstance(content.data, dict) else []
    if not isinstance(faqs, list):
        return None
    best_match = None
    best_score = 0
    for faq in faqs:
        if not isinstance(faq, dict):
            continue
        faq_question = str(faq.get("q", ""))
        faq_answer = str(faq.get("a", "")).strip()
        faq_tokens = {
            word for word in re.findall(r"[a-z0-9]+", faq_question.lower())
            if len(word) > 2 and word not in FAQ_STOP_WORDS
        }
        overlap = len(query_tokens & faq_tokens)
        score = overlap / max(1, min(len(query_tokens), len(faq_tokens)))
        if faq_answer and overlap >= 2 and score >= 0.5 and score > best_score:
            best_match = faq_answer
            best_score = score
    return best_match


def parse_prescription(image_source):
    """OCR an uploaded image from storage and match tokens to products."""
    text = ""
    try:
        import cv2
        import numpy as np
        import pytesseract
        if isinstance(image_source, bytes):
            image = cv2.imdecode(np.frombuffer(image_source, dtype=np.uint8), cv2.IMREAD_COLOR)
        elif hasattr(image_source, "open") and hasattr(image_source, "read"):
            image_source.open("rb")
            try:
                image_bytes = image_source.read()
            finally:
                image_source.close()
            image = cv2.imdecode(np.frombuffer(image_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
        else:
            image = cv2.imread(str(image_source))
        if image is not None:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
            text = pytesseract.image_to_string(gray, timeout=10)
    except Exception:
        logger.exception("Prescription OCR unavailable or failed")
    words = {word.lower() for word in re.findall(r"[A-Za-z]{3,}", text)}
    matches = []
    for product in Product.objects.filter(is_active=True).select_related("brand"):
        tokens = set(re.findall(r"[a-z]{3,}", product.name.lower()))
        if len(words & tokens) >= 1:
            matches.append({"id": product.id, "name": product.name, "confidence": min(0.95, 0.55 + .1 * len(words & tokens))})
    return {"ocr_text": text, "matches": matches[:12]}


def cart_safety_check(products):
    salts = []
    for product in products:
        salts.extend(product.active_salts.all())
    counts = Counter(s.id for s in salts)
    duplicate = [s.name for s in salts if counts[s.id] > 1]
    salt_ids = list({s.id for s in salts})
    interactions = DrugInteraction.objects.filter(salt_a_id__in=salt_ids, salt_b_id__in=salt_ids).select_related("salt_a", "salt_b")
    return {
        "duplicate_active_ingredients": sorted(set(duplicate)),
        "interactions": [{"severity": x.severity, "message": x.message, "salts": [x.salt_a.name, x.salt_b.name]} for x in interactions],
        "disclaimer": "This is an informational safety screen, not medical advice. Ask a doctor or pharmacist before taking medicines together.",
    }


def substitute_recommendations(product):
    salt_ids = list(product.active_salts.values_list("id", flat=True))
    if not salt_ids or not product.strength or not product.dosage_form:
        return Product.objects.none()
    # Match the full ingredient set, strength, and dosage form; a partial ingredient match is unsafe.
    candidates = Product.objects.filter(is_active=True, stock_quantity__gt=0, strength__iexact=product.strength, dosage_form__iexact=product.dosage_form, active_salts__in=salt_ids).exclude(id=product.id).filter(price__lte=product.price).distinct().prefetch_related("active_salts")
    matches = [candidate.id for candidate in candidates if set(candidate.active_salts.values_list("id", flat=True)) == set(salt_ids)]
    return Product.objects.filter(id__in=matches).order_by("price")[:6]


def symptom_search(query):
    keyword_map = {"fever": ["fever", "pain"], "headache": ["pain"], "cold": ["cold", "immunity"], "skin": ["skin", "personal"], "vitamin": ["vitamin", "supplement"], "cough": ["respiratory", "cold"]}
    terms = [term for key, values in keyword_map.items() if key in query.lower() for term in values]
    queryset = Product.objects.filter(is_active=True, product_type__in=["otc", "wellness"])
    if terms:
        from django.db.models import Q
        q = Q()
        for term in terms:
            q |= Q(category__name__icontains=term) | Q(name__icontains=term) | Q(description__icontains=term)
        queryset = queryset.filter(q)
    return queryset.distinct()[:12]


def simple_demand_forecast(days=30):
    from .models import OrderItem
    now = timezone.now()
    since = now - timedelta(days=90)
    eligible = Q(order_items__order__created_at__gte=since) & ~Q(order_items__order__status="cancelled")
    popular = Product.objects.annotate(units=Sum("order_items__quantity", filter=eligible)).filter(units__gt=0).order_by("-units")[:8]
    result = []
    for product in popular:
        historical = []
        for index in range(3):
            start = now - timedelta(days=90 - index * 30)
            end = start + timedelta(days=30)
            quantity = (OrderItem.objects.filter(product=product, order__created_at__gte=start,
                                                 order__created_at__lt=end)
                        .exclude(order__status="cancelled").aggregate(total=Sum("quantity"))["total"] or 0)
            historical.append(quantity)
        forecast = max(0, round(sum(historical) / 3))
        try:
            from sklearn.linear_model import LinearRegression
            forecast = max(0, round(float(LinearRegression().fit([[0], [1], [2]], historical).predict([[3]])[0])))
        except ImportError:
            pass
        result.append({"product": product.name, "historical_units": product.units, "forecast_next_30_days": forecast})
    return result


def chatbot_reply(question):
    lower = question.lower()
    if any(word in lower for word in ["emergency", "chest pain", "suicide", "overdose"]):
        return "I can't assess emergencies. Please contact local emergency services or a qualified medical professional right away."
    faq_answer = _faq_answer(question)
    if faq_answer:
        return faq_answer
    if re.search(r"return|refund|cancel", lower):
        return "For cancellations or returns, contact us with your order number. Sealed undamaged medicines can usually be returned within 7 days. We will verify eligibility and arrange a refund."
    if re.search(r"\b(?:prescriptions?|rx)\b", lower):
        return "Upload your prescription under My Account or during checkout. A pharmacist reviews and approves it before payment is released. This usually takes a few hours during business hours."
    if re.search(r"payment|razorpay|\b(?:cod|pay|upi)\b|cash on delivery|cash", lower):
        return "We accept Razorpay (cards, UPI, net banking) and Cash on Delivery (COD) for eligible orders under Rs 5,000. Choose your preferred method at checkout."
    if re.search(r"coupon|offer|promo|discount|code", lower):
        return "Browse current offers via the Offers link in navigation. Enter your coupon code at checkout. Newsletter subscribers receive exclusive discount codes via email."
    if re.search(r"free delivery|shipping charge|delivery charge|free shipping|delivery fee", lower):
        return "Delivery is FREE on all orders above Rs 499. Orders below Rs 499 have a flat Rs 49 shipping fee."
    if re.search(r"stock|available|out of stock|in stock|availability", lower):
        return "Check availability on each product page. Items showing Add to Cart are in stock. Use the Products tab here to search for alternatives if something is unavailable."
    if re.search(r"contact|address|where are you|opening|\bhours\b|phone|whatsapp|support", lower):
        cms = SiteContentCMS.objects.filter(key="contact-details", is_published=True).only("data").first()
        details = cms.data if cms and isinstance(cms.data, dict) else {}
        hours = details.get("hours")
        if re.search(r"\bhours\b|opening|timing|when", lower) and isinstance(hours, str) and hours.strip():
            return f"Support hours: {hours.strip()}. The store is open online 24/7. Use the WhatsApp button at bottom-right for quick help."
        return "Use the Contact page or the WhatsApp button at the bottom-right corner for quick support. Include your order number for order-related queries."
    if re.search(r"order|track|deliver|shipping|where is", lower):
        return "Track your order on the Track Order page using your HANE order number. We also email status updates at every step: placed, processing, shipped, out for delivery, and delivered."
    if re.search(r"\b(?:cart|basket|bag)\b|add to cart|remove from cart", lower):
        return "Use the Products tab above to find items and add them to your cart. Use the Cart tab to view, adjust quantities, or remove items without leaving this chat."
    if re.search(r"\b(?:login|account|password|otp|register)\b|sign in|sign up|signup", lower):
        return "Create a free account or sign in from the top-right corner. Registration uses a one-time OTP to your email. For password resets, use Forgot password on the login page."
    if re.search(r"wishlist|save|saved|favourite|favorite|heart", lower):
        return "Tap the heart icon on any product to save it to your wishlist. View saved products from the heart icon in the top navigation bar."
    if re.search(r"newsletter|subscribe|unsubscribe", lower):
        return "Subscribe to our newsletter at the bottom of the homepage for health tips and exclusive offers. To unsubscribe, click the link in any newsletter email."
    if re.search(r"interact|drug interaction|combine|together", lower):
        return "Our cart safety check automatically flags known drug interactions when you add medicines. Always consult your doctor or pharmacist before combining medicines."
    if re.search(r"otc|over the counter|without prescription|no prescription", lower):
        return "OTC products do not need a prescription. Add them directly to your cart and checkout immediately without pharmacist approval."
    if re.search(r"invoice|bill|receipt", lower):
        return "Order invoices are available in My Account - Orders. We also email a confirmation with the order summary after each purchase."
    if re.search(r"pincode|pin code|serviceable|deliver to|deliverable", lower):
        return "We deliver across India. Enter your pin code at checkout to confirm delivery availability and estimated delivery time."
    if re.search(r"product|\b(?:brand|catalog|price|medicine|tablet|capsule|syrup)\b", lower):
        return "Use the Products tab above to search by name, brand, or category. You can add items directly to your cart from here."
    return "I can help with orders, delivery, prescriptions, payments (Razorpay or COD), returns, coupons, and store policies. Use the Products tab to browse and add items to your cart right here!"

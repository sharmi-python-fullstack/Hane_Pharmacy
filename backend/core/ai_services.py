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
        return "I can’t assess emergencies. Please contact local emergency services or a qualified medical professional right away."
    faq_answer = _faq_answer(question)
    if faq_answer:
        return faq_answer
    if "prescription" in lower:
        return "You can upload a prescription from your cart or account. A pharmacist reviews prescription-only medicine before dispatch."
    if any(word in lower for word in ["delivery", "track", "order"]):
        return "You can track orders from the Track Order page using your HANE order number. We email each status update too."
    if "return" in lower or "cancel" in lower:
        return "For order changes, contact us promptly with your order number. Our team will check the order status and applicable policy."
    return "I can help you find OTC products, understand Hane Pharmacy policies, upload a prescription, or track an order. I don’t replace a doctor or pharmacist for medical advice."

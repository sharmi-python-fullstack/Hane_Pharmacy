"""Script to update chatbot_reply function in ai_services.py"""
import os

filepath = os.path.join(os.path.dirname(__file__), 'core', 'ai_services.py')

with open(filepath, encoding='utf-8') as f:
    content = f.read()

start = content.find('def chatbot_reply(question):')

new_func = '''def chatbot_reply(question):
    lower = question.lower()
    if any(word in lower for word in ["emergency", "chest pain", "suicide", "overdose"]):
        return "I can't assess emergencies. Please contact local emergency services or a qualified medical professional right away."
    faq_answer = _faq_answer(question)
    if faq_answer:
        return faq_answer
    if re.search(r"return|refund|cancel", lower):
        return "For cancellations or returns, contact us with your order number. Sealed undamaged medicines can usually be returned within 7 days. We will verify eligibility and arrange a refund."
    if re.search(r"\\b(?:prescriptions?|rx)\\b", lower):
        return "Upload your prescription under My Account or during checkout. A pharmacist reviews and approves it before payment is released. This usually takes a few hours during business hours."
    if re.search(r"payment|razorpay|\\b(?:cod|pay|upi)\\b|cash on delivery|cash", lower):
        return "We accept Razorpay (cards, UPI, net banking) and Cash on Delivery (COD) for eligible orders under Rs 5,000. Choose your preferred method at checkout."
    if re.search(r"coupon|offer|promo|discount|code", lower):
        return "Browse current offers via the Offers link in navigation. Enter your coupon code at checkout. Newsletter subscribers receive exclusive discount codes via email."
    if re.search(r"free delivery|shipping charge|delivery charge|free shipping|delivery fee", lower):
        return "Delivery is FREE on all orders above Rs 499. Orders below Rs 499 have a flat Rs 49 shipping fee."
    if re.search(r"stock|available|out of stock|in stock|availability", lower):
        return "Check availability on each product page. Items showing Add to Cart are in stock. Use the Products tab here to search for alternatives if something is unavailable."
    if re.search(r"contact|address|where are you|opening|\\bhours\\b|phone|whatsapp|support", lower):
        cms = SiteContentCMS.objects.filter(key="contact-details", is_published=True).only("data").first()
        details = cms.data if cms and isinstance(cms.data, dict) else {}
        hours = details.get("hours")
        if re.search(r"\\bhours\\b|opening|timing|when", lower) and isinstance(hours, str) and hours.strip():
            return f"Support hours: {hours.strip()}. The store is open online 24/7. Use the WhatsApp button at bottom-right for quick help."
        return "Use the Contact page or the WhatsApp button at the bottom-right corner for quick support. Include your order number for order-related queries."
    if re.search(r"order|track|deliver|shipping|where is", lower):
        return "Track your order on the Track Order page using your HANE order number. We also email status updates at every step: placed, processing, shipped, out for delivery, and delivered."
    if re.search(r"\\b(?:cart|basket|bag)\\b|add to cart|remove from cart", lower):
        return "Use the Products tab above to find items and add them to your cart. Use the Cart tab to view, adjust quantities, or remove items without leaving this chat."
    if re.search(r"\\b(?:login|account|password|otp|register)\\b|sign in|sign up|signup", lower):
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
    if re.search(r"product|\\b(?:brand|catalog|price|medicine|tablet|capsule|syrup)\\b", lower):
        return "Use the Products tab above to search by name, brand, or category. You can add items directly to your cart from here."
    return "I can help with orders, delivery, prescriptions, payments (Razorpay or COD), returns, coupons, and store policies. Use the Products tab to browse and add items to your cart right here!"
'''

new_content = content[:start] + new_func

with open(filepath, 'w', encoding='utf-8') as f:
    f.write(new_content)

print('chatbot_reply updated successfully!')

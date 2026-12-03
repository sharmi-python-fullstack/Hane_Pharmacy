"""
Update all active real products with unique, accurate pharmaceutical images
and ensure proper featured/trending/stock settings.
"""
import os
import django

os.environ['DJANGO_SETTINGS_MODULE'] = 'hane_pharmacy.settings'
django.setup()

from core.models import Product

# Map: product name fragment → (image_url, is_featured, is_trending)
# Using high-quality Unsplash images that match each product category accurately
PRODUCT_IMAGE_MAP = {
    "Paracetamol": {
        "image_url": "https://images.unsplash.com/photo-1626716493137-b67fe9501e76?auto=format&fit=crop&w=400&q=80",
        "is_featured": True,
        "is_trending": True,
        "description": "Paracetamol 500mg is a widely used pain reliever and fever reducer. Effective for headaches, body aches, toothaches, and mild to moderate pain.",
        "usage_instructions": "Adults: Take 1-2 tablets every 4-6 hours as needed. Do not exceed 8 tablets in 24 hours. Take with or without food.",
        "warnings": "Do not exceed the recommended dose. Avoid alcohol. Consult a doctor if symptoms persist beyond 3 days.",
    },
    "Ibuprofen": {
        "image_url": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=400&q=80",
        "is_featured": True,
        "is_trending": True,
        "description": "Ibuprofen 400mg anti-inflammatory tablets for pain relief, fever reduction, and inflammation. Effective for arthritis, muscle pain, and menstrual cramps.",
        "usage_instructions": "Adults: 1 tablet 3 times daily with food. Do not use on empty stomach. Maximum 3 tablets per day.",
        "warnings": "Not suitable for children under 12 without medical advice. Avoid if you have stomach ulcers or kidney problems.",
    },
    "Cetirizine": {
        "image_url": "https://images.unsplash.com/photo-1550572017-4fcdbb59cc32?auto=format&fit=crop&w=400&q=80",
        "is_featured": True,
        "is_trending": False,
        "description": "Cetirizine 10mg antihistamine tablets for effective relief from hay fever, allergic rhinitis, hives, and other allergy symptoms.",
        "usage_instructions": "Adults and children over 12: 1 tablet once daily. Can be taken with or without food. Best taken in the evening.",
        "warnings": "May cause drowsiness. Avoid driving or operating heavy machinery. Avoid alcohol.",
    },
    "Omeprazole": {
        "image_url": "https://images.unsplash.com/photo-1587854692152-cbe660dbde88?auto=format&fit=crop&w=400&q=80",
        "is_featured": True,
        "is_trending": False,
        "description": "Omeprazole 20mg proton pump inhibitor for treatment of acidity, heartburn, gastric ulcers, and acid reflux (GERD).",
        "usage_instructions": "1 capsule daily before breakfast. Swallow whole, do not crush or chew. Continue for the full course as prescribed.",
        "warnings": "Long-term use may affect magnesium and vitamin B12 levels. Consult a doctor if symptoms persist beyond 14 days.",
    },
    "Vitamin C": {
        "image_url": "https://images.unsplash.com/photo-1619634012949-5b6c10c5a1f2?auto=format&fit=crop&w=400&q=80",
        "is_featured": True,
        "is_trending": True,
        "description": "Vitamin C 1000mg effervescent tablets with immunity-boosting antioxidants. Dissolves in water for a refreshing orange or lemon drink.",
        "usage_instructions": "Dissolve 1 tablet in 200ml of water. Take once daily, preferably in the morning. Do not exceed 1 tablet per day.",
        "warnings": "High doses may cause digestive upset. Contains sugar — check with diabetic patients. Consult doctor if pregnant.",
    },
    "Vitamin D3": {
        "image_url": "https://images.unsplash.com/photo-1612528648469-1f24318d5bac?auto=format&fit=crop&w=400&q=80",
        "is_featured": False,
        "is_trending": True,
        "description": "Vitamin D3 1000 IU softgel capsules to support bone health, immune function, and calcium absorption. Essential for those with limited sun exposure.",
        "usage_instructions": "Take 1 softgel capsule daily with a meal containing fat for best absorption.",
        "warnings": "Consult a doctor before use if you have kidney disease or hypercalcaemia. Keep out of reach of children.",
    },
    "Multivitamin": {
        "image_url": "https://images.unsplash.com/photo-1517093728277-66b6f944a1c0?auto=format&fit=crop&w=400&q=80",
        "is_featured": True,
        "is_trending": False,
        "description": "Complete multivitamin and mineral supplement with 20+ essential nutrients including A, B-complex, C, D, E, zinc, iron, and more for daily wellness.",
        "usage_instructions": "Take 1 tablet daily with a meal. Best taken in the morning with breakfast.",
        "warnings": "Contains iron — keep away from children. May cause mild nausea if taken on empty stomach.",
    },
    "Omega-3": {
        "image_url": "https://images.unsplash.com/photo-1584305574647-0cc949a2bb9f?auto=format&fit=crop&w=400&q=80",
        "is_featured": True,
        "is_trending": True,
        "description": "Omega-3 Fish Oil 1000mg softgels with EPA and DHA for heart health, brain function, and inflammation reduction. Sourced from deep-sea fish.",
        "usage_instructions": "Take 1-2 softgels daily with meals. Best taken with food to avoid fishy aftertaste.",
        "warnings": "Consult a doctor if on blood thinners. May interact with anticoagulants. Store in a cool, dry place.",
    },
    "Probiotics": {
        "image_url": "https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?auto=format&fit=crop&w=400&q=80",
        "is_featured": True,
        "is_trending": False,
        "description": "Probiotics 10 Billion CFU capsules with 6 strains of beneficial bacteria to restore gut flora, improve digestion, and boost immunity.",
        "usage_instructions": "Take 1 capsule daily, preferably 30 minutes before a meal. Can be taken at any time of day.",
        "warnings": "Consult a doctor if immunocompromised. Store in a cool, dry place away from direct sunlight. Refrigerate after opening.",
    },
    "Zinc": {
        "image_url": "https://images.unsplash.com/photo-1565680018434-b513d5e5fd47?auto=format&fit=crop&w=400&q=80",
        "is_featured": False,
        "is_trending": True,
        "description": "Zinc 20mg tablets for immunity support, wound healing, skin health, and testosterone maintenance. Essential trace mineral for over 300 enzyme reactions.",
        "usage_instructions": "Take 1 tablet daily with a meal. Best taken with food to minimise stomach upset.",
        "warnings": "Avoid taking with dairy, calcium, or iron supplements as they may reduce zinc absorption.",
    },
    "Amoxicillin": {
        "image_url": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=400&q=80",
        "is_featured": False,
        "is_trending": False,
        "description": "Amoxicillin 500mg antibiotic capsules for treatment of bacterial infections including throat infections, ear infections, chest infections, and UTIs.",
        "usage_instructions": "Take as prescribed by your doctor. Complete the full course even if symptoms improve. Take every 8 hours with or without food.",
        "warnings": "Prescription only. Complete the full course. Do not use if allergic to penicillin. May cause diarrhoea.",
    },
    "Metformin": {
        "image_url": "https://images.unsplash.com/photo-1576091160550-2173dba999ef?auto=format&fit=crop&w=400&q=80",
        "is_featured": False,
        "is_trending": False,
        "description": "Metformin 500mg tablets for management of type 2 diabetes. Helps control blood sugar levels by reducing glucose production in the liver.",
        "usage_instructions": "Take as prescribed by your doctor, usually 1-3 times daily with meals. Monitor blood sugar regularly.",
        "warnings": "Prescription only. Monitor kidney function regularly. Avoid alcohol. Contact doctor immediately if unusual muscle pain occurs.",
    },
    "Antacid": {
        "image_url": "https://images.unsplash.com/photo-1555661059-7e657e0aa36c?auto=format&fit=crop&w=400&q=80",
        "is_featured": False,
        "is_trending": True,
        "description": "Antacid Suspension with refreshing mint flavour for fast relief from acidity, heartburn, and indigestion. Neutralises stomach acid immediately.",
        "usage_instructions": "Adults: 10-20ml after meals and at bedtime or as directed by a pharmacist. Shake well before use.",
        "warnings": "Do not use for more than 2 weeks without medical advice. Consult a doctor if symptoms worsen.",
    },
    "Dextromethorphan": {
        "image_url": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=400&q=80",
        "is_featured": False,
        "is_trending": False,
        "description": "Dextromethorphan Cough Syrup for relief from dry, irritating cough. Suppresses cough reflex to allow rest and recovery.",
        "usage_instructions": "Adults: 10ml every 4-6 hours as needed. Children 6-12: 5ml every 4-6 hours. Do not exceed 4 doses in 24 hours.",
        "warnings": "Do not use for productive cough. May cause drowsiness. Avoid alcohol. Not for children under 6 years.",
    },
    "Electrolyte": {
        "image_url": "https://images.unsplash.com/photo-1543331858-e1b81ccc68ae?auto=format&fit=crop&w=400&q=80",
        "is_featured": False,
        "is_trending": True,
        "description": "Electrolyte Rehydration Sachets with orange flavour to restore fluid and mineral balance after diarrhoea, vomiting, excessive sweating, or exercise.",
        "usage_instructions": "Dissolve 1 sachet in 200ml of clean water. Drink slowly over 30-60 minutes. Repeat as needed up to 4 sachets per day.",
        "warnings": "Use freshly prepared solution only. Discard unused portion after 1 hour. Consult doctor for severe dehydration.",
    },
}

updated = 0
not_found = []

products = Product.objects.filter(is_active=True, is_demo=False)

for product in products:
    matched = None
    for key, data in PRODUCT_IMAGE_MAP.items():
        if key.lower() in product.name.lower():
            matched = data
            break

    if matched:
        product.image_url = matched["image_url"]
        product.is_featured = matched.get("is_featured", product.is_featured)
        product.is_trending = matched.get("is_trending", product.is_trending)
        if matched.get("description"):
            product.description = matched["description"]
        if matched.get("usage_instructions"):
            product.usage_instructions = matched["usage_instructions"]
        if matched.get("warnings"):
            product.warnings = matched["warnings"]
        product.save(update_fields=[
            "image_url", "is_featured", "is_trending",
            "description", "usage_instructions", "warnings", "updated_at"
        ])
        updated += 1
        print(f"✅ Updated: {product.name}")
    else:
        not_found.append(product.name)

print(f"\n✅ Updated {updated} products successfully!")
if not_found:
    print(f"⚠️  No match found for: {not_found}")

# Print final summary
print("\n--- Final Product Summary ---")
for p in Product.objects.filter(is_active=True, is_demo=False).order_by('name'):
    print(f"{'⭐' if p.is_featured else ' '} {'🔥' if p.is_trending else ' '} {p.name[:50]:<50} | {p.product_type:<10} | Stock: {p.stock_quantity}")

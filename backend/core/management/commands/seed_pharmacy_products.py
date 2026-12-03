"""
Seed real pharmacy products with proper images, descriptions, and pricing.
Uses authentic pharmaceutical product data with real Unsplash images.
Run with: python manage.py seed_pharmacy_products
"""
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils.text import slugify

from core.models import ActiveSalt, Category, Coupon, HeroBanner, MedicalBrand, Product, SiteContentCMS


PRODUCTS = [
    # OTC Medicines
    {
        "sku": "HANE-OTC-001",
        "name": "Paracetamol 500mg Tablets",
        "product_type": "otc",
        "category": "Fever & Pain Relief",
        "brand": "Hane Care",
        "strength": "500mg",
        "dosage_form": "Tablet",
        "pack_size": "10 tablets",
        "price": Decimal("22.00"),
        "mrp": Decimal("25.00"),
        "tax_rate": Decimal("5.00"),
        "stock_quantity": 500,
        "is_featured": True,
        "is_trending": True,
        "rating": Decimal("4.7"),
        "review_count": 312,
        "image_url": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=400&q=80",
        "description": "Paracetamol 500mg is a trusted analgesic and antipyretic used to relieve mild to moderate pain and reduce fever. Each tablet contains 500mg of Paracetamol as the active ingredient.",
        "usage_instructions": "Adults and children over 12 years: 1–2 tablets every 4–6 hours. Do not exceed 8 tablets in 24 hours. Take with water. Can be taken with or without food.",
        "warnings": "Do not take with other paracetamol-containing medicines. Avoid alcohol. Consult a doctor if symptoms persist for more than 3 days. Not suitable for children under 12.",
        "active_salts": ["Paracetamol"],
    },
    {
        "sku": "HANE-OTC-002",
        "name": "Ibuprofen 400mg Film-Coated Tablets",
        "product_type": "otc",
        "category": "Fever & Pain Relief",
        "brand": "Hane Care",
        "strength": "400mg",
        "dosage_form": "Tablet",
        "pack_size": "15 tablets",
        "price": Decimal("48.00"),
        "mrp": Decimal("58.00"),
        "tax_rate": Decimal("5.00"),
        "stock_quantity": 350,
        "is_featured": True,
        "is_trending": False,
        "rating": Decimal("4.5"),
        "review_count": 198,
        "image_url": "https://images.unsplash.com/photo-1587854692152-cbe660dbde88?auto=format&fit=crop&w=400&q=80",
        "description": "Ibuprofen 400mg provides effective relief from mild to moderate pain, inflammation, and fever. It is an NSAID (Non-Steroidal Anti-Inflammatory Drug) suitable for headache, dental pain, period pain, and muscular pain.",
        "usage_instructions": "Adults: Take 1 tablet every 4–6 hours with food or milk. Do not exceed 3 tablets in 24 hours. Swallow whole with plenty of water.",
        "warnings": "Not suitable for children under 12. Avoid if you have stomach ulcers, kidney disease, or are pregnant (especially in the third trimester). Do not take alongside other NSAIDs or blood thinners without medical advice.",
        "active_salts": ["Ibuprofen"],
    },
    {
        "sku": "HANE-OTC-003",
        "name": "Cetirizine 10mg Anti-Allergy Tablets",
        "product_type": "otc",
        "category": "Allergy & Cold",
        "brand": "Hane Care",
        "strength": "10mg",
        "dosage_form": "Tablet",
        "pack_size": "10 tablets",
        "price": Decimal("35.00"),
        "mrp": Decimal("42.00"),
        "tax_rate": Decimal("5.00"),
        "stock_quantity": 420,
        "is_featured": True,
        "is_trending": True,
        "rating": Decimal("4.6"),
        "review_count": 267,
        "image_url": "https://images.unsplash.com/photo-1471864190281-a93a3070b6de?auto=format&fit=crop&w=400&q=80",
        "description": "Cetirizine 10mg is a second-generation antihistamine that provides 24-hour relief from seasonal and perennial allergic rhinitis, urticaria, and other allergic conditions with minimal drowsiness.",
        "usage_instructions": "Adults and children over 12: 1 tablet once daily, preferably in the evening. Can be taken with or without food.",
        "warnings": "May cause mild drowsiness in some people. Avoid alcohol. Use with caution if driving or operating machinery. Consult a doctor if pregnant or breastfeeding.",
        "active_salts": ["Cetirizine Hydrochloride"],
    },
    {
        "sku": "HANE-OTC-004",
        "name": "Omeprazole 20mg Gastro-Resistant Capsules",
        "product_type": "otc",
        "category": "Digestive Health",
        "brand": "Hane Care",
        "strength": "20mg",
        "dosage_form": "Capsule",
        "pack_size": "14 capsules",
        "price": Decimal("95.00"),
        "mrp": Decimal("115.00"),
        "tax_rate": Decimal("12.00"),
        "stock_quantity": 280,
        "is_featured": True,
        "is_trending": False,
        "rating": Decimal("4.4"),
        "review_count": 143,
        "image_url": "https://images.unsplash.com/photo-1550572017-edd951b55104?auto=format&fit=crop&w=400&q=80",
        "description": "Omeprazole 20mg is a proton pump inhibitor (PPI) that reduces the amount of acid produced in the stomach. Used for the treatment of heartburn, acid reflux, and stomach ulcers.",
        "usage_instructions": "Adults: 1 capsule once daily for 14 days. Swallow whole. Best taken 30 minutes before a meal. Do not crush or chew.",
        "warnings": "Do not use for more than 14 days continuously without medical advice. Consult a doctor if symptoms worsen or do not improve. May interact with certain blood thinners.",
        "active_salts": ["Omeprazole"],
    },
    {
        "sku": "HANE-OTC-005",
        "name": "Vitamin C 1000mg Effervescent Tablets",
        "product_type": "wellness",
        "category": "Vitamins & Supplements",
        "brand": "Hane Wellness",
        "strength": "1000mg",
        "dosage_form": "Effervescent Tablet",
        "pack_size": "20 tablets",
        "price": Decimal("185.00"),
        "mrp": Decimal("220.00"),
        "tax_rate": Decimal("5.00"),
        "stock_quantity": 600,
        "is_featured": True,
        "is_trending": True,
        "rating": Decimal("4.8"),
        "review_count": 445,
        "image_url": "https://images.unsplash.com/photo-1512069772995-ec65ed45afd6?auto=format&fit=crop&w=400&q=80",
        "description": "High-dose Vitamin C 1000mg effervescent formula supports immune function, acts as a powerful antioxidant, and aids in collagen synthesis. Each tablet dissolves in water to create a refreshing orange-flavoured drink.",
        "usage_instructions": "Dissolve 1 tablet in 200ml of water. Take once daily, preferably in the morning. Do not exceed the recommended dose.",
        "warnings": "Consult a doctor before use if you have kidney stones or are on blood thinners. Doses above 2000mg per day may cause digestive discomfort.",
        "active_salts": ["Ascorbic Acid"],
    },
    {
        "sku": "HANE-OTC-006",
        "name": "Vitamin D3 1000 IU Softgel Capsules",
        "product_type": "wellness",
        "category": "Vitamins & Supplements",
        "brand": "Hane Wellness",
        "strength": "1000 IU",
        "dosage_form": "Softgel Capsule",
        "pack_size": "60 capsules",
        "price": Decimal("249.00"),
        "mrp": Decimal("299.00"),
        "tax_rate": Decimal("5.00"),
        "stock_quantity": 480,
        "is_featured": True,
        "is_trending": True,
        "rating": Decimal("4.7"),
        "review_count": 389,
        "image_url": "https://images.unsplash.com/photo-1584017911766-d451b3d0e843?auto=format&fit=crop&w=400&q=80",
        "description": "Vitamin D3 (Cholecalciferol) 1000 IU supports strong bones, immune function, and overall wellbeing. These small, easy-to-swallow softgel capsules are formulated for maximum absorption.",
        "usage_instructions": "Adults: Take 1 capsule daily with a meal containing fat for better absorption. Best taken in the morning.",
        "warnings": "Do not exceed the recommended dose without medical guidance. Very high doses of Vitamin D can cause toxicity. Consult a doctor if you have hypercalcaemia.",
        "active_salts": ["Cholecalciferol"],
    },
    {
        "sku": "HANE-OTC-007",
        "name": "Antacid Suspension — Mint Flavour",
        "product_type": "otc",
        "category": "Digestive Health",
        "brand": "Hane Care",
        "strength": "Aluminium Hydroxide 200mg + Magnesium Hydroxide 200mg per 5ml",
        "dosage_form": "Suspension",
        "pack_size": "200ml bottle",
        "price": Decimal("78.00"),
        "mrp": Decimal("90.00"),
        "tax_rate": Decimal("5.00"),
        "stock_quantity": 320,
        "is_featured": False,
        "is_trending": True,
        "rating": Decimal("4.3"),
        "review_count": 92,
        "image_url": "https://images.unsplash.com/photo-1576091160550-2173dba999ef?auto=format&fit=crop&w=400&q=80",
        "description": "Fast-acting antacid suspension that neutralises excess stomach acid, providing rapid relief from heartburn, indigestion, and acid reflux. Refreshing mint flavour.",
        "usage_instructions": "Adults: 10–20ml (2–4 tsp) after meals and at bedtime, or as directed by a doctor. Shake well before use.",
        "warnings": "Not suitable for children under 12 without medical advice. Do not take within 2 hours of other medicines. Contains aluminium — avoid in patients with kidney failure.",
        "active_salts": ["Aluminium Hydroxide", "Magnesium Hydroxide"],
    },
    {
        "sku": "HANE-OTC-008",
        "name": "Dextromethorphan Cough Syrup",
        "product_type": "otc",
        "category": "Allergy & Cold",
        "brand": "Hane Care",
        "strength": "15mg per 5ml",
        "dosage_form": "Syrup",
        "pack_size": "100ml bottle",
        "price": Decimal("68.00"),
        "mrp": Decimal("80.00"),
        "tax_rate": Decimal("5.00"),
        "stock_quantity": 280,
        "is_featured": False,
        "is_trending": False,
        "rating": Decimal("4.2"),
        "review_count": 76,
        "image_url": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=400&q=80",
        "description": "Dextromethorphan syrup is an effective cough suppressant for dry, irritating coughs. It acts on the cough centre in the brain to reduce the urge to cough.",
        "usage_instructions": "Adults: 10ml every 4 hours as needed. Do not exceed 60ml in 24 hours. Children 6–12 years: 5ml every 4 hours (max 30ml/day). Use the dosing cup provided.",
        "warnings": "Do not use for persistent or productive cough. Avoid alcohol. Consult a doctor if cough lasts more than 7 days or is accompanied by fever or rash.",
        "active_salts": ["Dextromethorphan Hydrobromide"],
    },
    {
        "sku": "HANE-OTC-009",
        "name": "Multivitamin & Minerals Complete Tablets",
        "product_type": "wellness",
        "category": "Vitamins & Supplements",
        "brand": "Hane Wellness",
        "strength": "One-a-day formula",
        "dosage_form": "Tablet",
        "pack_size": "30 tablets",
        "price": Decimal("325.00"),
        "mrp": Decimal("390.00"),
        "tax_rate": Decimal("5.00"),
        "stock_quantity": 520,
        "is_featured": True,
        "is_trending": True,
        "rating": Decimal("4.6"),
        "review_count": 521,
        "image_url": "https://images.unsplash.com/photo-1471864190281-a93a3070b6de?auto=format&fit=crop&w=400&q=80",
        "description": "A comprehensive once-daily multivitamin and mineral supplement containing 23 essential nutrients including Vitamins A, B-complex, C, D3, E, K2, and key minerals like Zinc, Iron, and Selenium to support overall health and vitality.",
        "usage_instructions": "Take 1 tablet daily with a meal. Do not chew — swallow whole with water.",
        "warnings": "Contains iron — keep out of reach of children. Not a substitute for a balanced diet. Consult a doctor if pregnant, breastfeeding, or on other medications.",
        "active_salts": ["Ascorbic Acid", "Cholecalciferol"],
    },
    {
        "sku": "HANE-OTC-010",
        "name": "Electrolyte Rehydration Sachet — Orange",
        "product_type": "otc",
        "category": "Digestive Health",
        "brand": "Hane Care",
        "strength": "ORS formula (WHO)",
        "dosage_form": "Oral Powder Sachet",
        "pack_size": "10 sachets",
        "price": Decimal("55.00"),
        "mrp": Decimal("65.00"),
        "tax_rate": Decimal("5.00"),
        "stock_quantity": 750,
        "is_featured": False,
        "is_trending": True,
        "rating": Decimal("4.5"),
        "review_count": 158,
        "image_url": "https://images.unsplash.com/photo-1550572017-edd951b55104?auto=format&fit=crop&w=400&q=80",
        "description": "WHO-formula Oral Rehydration Salts (ORS) in a convenient sachet. Replenishes lost fluids, sodium, potassium, and glucose during diarrhoea, vomiting, or excessive sweating. Pleasant orange flavour.",
        "usage_instructions": "Dissolve 1 sachet in 200ml of clean drinking water. Stir well. Use within 1 hour of preparation. Drink frequently in small amounts, especially during illness.",
        "warnings": "Consult a doctor for persistent diarrhoea lasting more than 2 days. Do not add sugar or salt. Keep prepared solution refrigerated and discard after 24 hours.",
        "active_salts": ["Sodium Chloride", "Potassium Chloride"],
    },
    # Prescription medicines
    {
        "sku": "HANE-RX-001",
        "name": "Amoxicillin 500mg Capsules",
        "product_type": "rx",
        "category": "Antibiotics",
        "brand": "Hane Care",
        "strength": "500mg",
        "dosage_form": "Capsule",
        "pack_size": "21 capsules",
        "price": Decimal("145.00"),
        "mrp": Decimal("168.00"),
        "tax_rate": Decimal("12.00"),
        "stock_quantity": 200,
        "is_featured": False,
        "is_trending": False,
        "rating": Decimal("4.5"),
        "review_count": 89,
        "image_url": "https://images.unsplash.com/photo-1587854692152-cbe660dbde88?auto=format&fit=crop&w=400&q=80",
        "description": "Amoxicillin 500mg is a broad-spectrum penicillin antibiotic used to treat a wide range of bacterial infections including respiratory tract infections, urinary tract infections, ear infections, and skin infections. Prescription required.",
        "usage_instructions": "Take as directed by your doctor. Typically 1 capsule three times daily, with or without food. Complete the full course even if symptoms improve.",
        "warnings": "PRESCRIPTION ONLY. Do not use if allergic to penicillin. Inform your doctor of all current medications. May cause diarrhoea — take with probiotics if recommended. Complete the full antibiotic course.",
        "active_salts": ["Amoxicillin Trihydrate"],
    },
    {
        "sku": "HANE-RX-002",
        "name": "Metformin 500mg Tablets",
        "product_type": "rx",
        "category": "Diabetes Care",
        "brand": "Hane Care",
        "strength": "500mg",
        "dosage_form": "Tablet",
        "pack_size": "60 tablets",
        "price": Decimal("88.00"),
        "mrp": Decimal("105.00"),
        "tax_rate": Decimal("5.00"),
        "stock_quantity": 350,
        "is_featured": False,
        "is_trending": False,
        "rating": Decimal("4.6"),
        "review_count": 234,
        "image_url": "https://images.unsplash.com/photo-1584017911766-d451b3d0e843?auto=format&fit=crop&w=400&q=80",
        "description": "Metformin 500mg is a first-line oral antidiabetic medicine that reduces blood glucose levels. It works by decreasing glucose production in the liver and improving insulin sensitivity. Prescription required.",
        "usage_instructions": "Take as directed by your doctor. Usually 1 tablet twice daily with meals to reduce stomach upset. Do not crush or chew extended-release tablets.",
        "warnings": "PRESCRIPTION ONLY. Monitor blood glucose regularly. Inform your doctor before any surgery or imaging procedure using contrast dye. Stop if you develop lactic acidosis symptoms (muscle pain, difficulty breathing).",
        "active_salts": ["Metformin Hydrochloride"],
    },
    # Wellness products
    {
        "sku": "HANE-WEL-001",
        "name": "Omega-3 Fish Oil 1000mg Softgels",
        "product_type": "wellness",
        "category": "Vitamins & Supplements",
        "brand": "Hane Wellness",
        "strength": "1000mg (EPA 180mg + DHA 120mg)",
        "dosage_form": "Softgel Capsule",
        "pack_size": "60 capsules",
        "price": Decimal("349.00"),
        "mrp": Decimal("420.00"),
        "tax_rate": Decimal("5.00"),
        "stock_quantity": 400,
        "is_featured": True,
        "is_trending": True,
        "rating": Decimal("4.7"),
        "review_count": 672,
        "image_url": "https://images.unsplash.com/photo-1512069772995-ec65ed45afd6?auto=format&fit=crop&w=400&q=80",
        "description": "High-purity Omega-3 Fish Oil 1000mg softgels providing 180mg EPA and 120mg DHA per capsule. Supports heart health, brain function, joint flexibility, and healthy vision. Molecularly distilled for purity.",
        "usage_instructions": "Take 1–2 softgels daily with a meal. For heart health benefits, 2 capsules per day is recommended.",
        "warnings": "Consult a doctor if on blood thinners or anticoagulants. If you are allergic to fish or shellfish, do not use. Store in a cool, dry place.",
        "active_salts": [],
    },
    {
        "sku": "HANE-WEL-002",
        "name": "Probiotics 10 Billion CFU Capsules",
        "product_type": "wellness",
        "category": "Digestive Health",
        "brand": "Hane Wellness",
        "strength": "10 Billion CFU",
        "dosage_form": "Capsule",
        "pack_size": "30 capsules",
        "price": Decimal("595.00"),
        "mrp": Decimal("699.00"),
        "tax_rate": Decimal("5.00"),
        "stock_quantity": 320,
        "is_featured": True,
        "is_trending": True,
        "rating": Decimal("4.8"),
        "review_count": 384,
        "image_url": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=400&q=80",
        "description": "Advanced probiotic formula with 10 Billion CFU across 7 scientifically studied strains including Lactobacillus acidophilus and Bifidobacterium lactis. Supports gut microbiome health, digestive comfort, and immune function.",
        "usage_instructions": "Take 1 capsule daily, ideally with breakfast or as directed by a healthcare professional. Store in the refrigerator for best potency.",
        "warnings": "Consult a doctor if you are immunocompromised or have a serious illness. Refrigerate after opening. Some users may experience mild bloating initially.",
        "active_salts": [],
    },
    {
        "sku": "HANE-WEL-003",
        "name": "Zinc 20mg Immunity Support Tablets",
        "product_type": "wellness",
        "category": "Vitamins & Supplements",
        "brand": "Hane Wellness",
        "strength": "20mg",
        "dosage_form": "Tablet",
        "pack_size": "60 tablets",
        "price": Decimal("199.00"),
        "mrp": Decimal("240.00"),
        "tax_rate": Decimal("5.00"),
        "stock_quantity": 460,
        "is_featured": True,
        "is_trending": False,
        "rating": Decimal("4.6"),
        "review_count": 291,
        "image_url": "https://images.unsplash.com/photo-1471864190281-a93a3070b6de?auto=format&fit=crop&w=400&q=80",
        "description": "Zinc 20mg tablets support a healthy immune system, wound healing, skin health, and normal testosterone levels. Zinc is an essential mineral involved in over 300 enzymatic reactions in the body.",
        "usage_instructions": "Take 1 tablet daily with a meal. For best absorption, take separately from calcium or iron supplements.",
        "warnings": "Do not exceed 40mg of Zinc per day from all sources without medical advice. Long-term high-dose zinc may interfere with copper absorption.",
        "active_salts": ["Zinc Sulphate"],
    },
]

# Category images from Unsplash
CATEGORY_DATA = {
    "Fever & Pain Relief": {
        "image_url": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=900&q=80",
        "icon": "HeartPulse",
        "description": "Trusted analgesics and antipyretics for pain and fever relief.",
    },
    "Allergy & Cold": {
        "image_url": "https://images.unsplash.com/photo-1471864190281-a93a3070b6de?auto=format&fit=crop&w=900&q=80",
        "icon": "Wind",
        "description": "Antihistamines, decongestants, and cold remedies.",
    },
    "Digestive Health": {
        "image_url": "https://images.unsplash.com/photo-1550572017-edd951b55104?auto=format&fit=crop&w=900&q=80",
        "icon": "HeartPulse",
        "description": "Antacids, probiotics, and digestive care products.",
    },
    "Vitamins & Supplements": {
        "image_url": "https://images.unsplash.com/photo-1512069772995-ec65ed45afd6?auto=format&fit=crop&w=900&q=80",
        "icon": "Sparkles",
        "description": "Vitamins, minerals, and nutritional supplements for every need.",
    },
    "Antibiotics": {
        "image_url": "https://images.unsplash.com/photo-1587854692152-cbe660dbde88?auto=format&fit=crop&w=900&q=80",
        "icon": "ShieldCheck",
        "description": "Prescription antibiotic medicines. Pharmacist approval required.",
    },
    "Diabetes Care": {
        "image_url": "https://images.unsplash.com/photo-1584017911766-d451b3d0e843?auto=format&fit=crop&w=900&q=80",
        "icon": "HeartPulse",
        "description": "Diabetes management medicines and monitoring supplies.",
    },
}

# Brands with real logo-style images
BRAND_DATA = {
    "Hane Care": {
        "logo_url": "https://placehold.co/360x180/ECFDF5/0F766E?text=Hane+Care",
        "offer_text": "Trusted pharmacy essentials",
        "is_featured": True,
    },
    "Hane Wellness": {
        "logo_url": "https://placehold.co/360x180/F3E8FF/7C3AED?text=Hane+Wellness",
        "offer_text": "Up to 15% off supplements",
        "is_featured": True,
    },
}

# Hero banners with real pharmaceutical images
BANNERS = [
    {
        "title": "Medicines you can trust",
        "subtitle": "Shop genuine OTC and prescription medicines. Fast delivery, pharmacist-verified.",
        "cta_label": "Shop medicines",
        "cta_url": "/shop",
        "image_url": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=1600&q=85",
        "background_color": "#ECFDF5",
        "sort_order": 1,
    },
    {
        "title": "Wellness for every day",
        "subtitle": "Vitamins, supplements, and wellness essentials delivered to your door.",
        "cta_label": "Explore wellness",
        "cta_url": "/shop?type=wellness",
        "image_url": "https://images.unsplash.com/photo-1512069772995-ec65ed45afd6?auto=format&fit=crop&w=1600&q=85",
        "background_color": "#F3E8FF",
        "sort_order": 2,
    },
    {
        "title": "Prescription care, simplified",
        "subtitle": "Upload your prescription. Our pharmacist reviews and approves before dispatch.",
        "cta_label": "Upload prescription",
        "cta_url": "/account?tab=prescriptions",
        "image_url": "https://images.unsplash.com/photo-1576091160550-2173dba999ef?auto=format&fit=crop&w=1600&q=85",
        "background_color": "#EFF6FF",
        "sort_order": 3,
    },
    {
        "title": "Up to 20% off on supplements",
        "subtitle": "Stock up on vitamins and health essentials at great prices. Limited time offer.",
        "cta_label": "View offers",
        "cta_url": "/shop?coupon=CARE10&type=wellness",
        "image_url": "https://images.unsplash.com/photo-1587854692152-cbe660dbde88?auto=format&fit=crop&w=1600&q=85",
        "background_color": "#FFF7ED",
        "sort_order": 4,
    },
]


class Command(BaseCommand):
    help = "Seed real pharmacy products with proper images and descriptions."

    def add_arguments(self, parser):
        parser.add_argument("--clear", action="store_true", help="Delete existing seeded products before re-seeding.")

    def handle(self, *args, **options):
        if options["clear"]:
            skus = [p["sku"] for p in PRODUCTS]
            deleted, _ = Product.objects.filter(sku__in=skus).delete()
            self.stdout.write(self.style.WARNING(f"Deleted {deleted} existing pharmacy products."))

        # --- Categories ---
        self.stdout.write("Seeding categories...")
        categories = {}
        for index, (name, info) in enumerate(CATEGORY_DATA.items()):
            cat, created = Category.objects.get_or_create(
                name=name,
                defaults={
                    "description": info["description"],
                    "image_url": info["image_url"],
                    "icon": info["icon"],
                    "sort_order": index,
                    "is_active": True,
                },
            )
            if not created:
                cat.image_url = info["image_url"]
                cat.is_active = True
                cat.save(update_fields=["image_url", "is_active", "updated_at"])
            categories[name] = cat

        # --- Brands ---
        self.stdout.write("Seeding brands...")
        brands = {}
        for name, info in BRAND_DATA.items():
            brand, created = MedicalBrand.objects.get_or_create(
                name=name,
                defaults={
                    "logo_url": info["logo_url"],
                    "offer_text": info["offer_text"],
                    "is_featured": info["is_featured"],
                },
            )
            if not created:
                brand.logo_url = info["logo_url"]
                brand.offer_text = info["offer_text"]
                brand.is_featured = info["is_featured"]
                brand.save(update_fields=["logo_url", "offer_text", "is_featured", "updated_at"])
            brands[name] = brand

        # --- Active Salts ---
        self.stdout.write("Seeding active salts...")
        all_salt_names = set()
        for p in PRODUCTS:
            all_salt_names.update(p.get("active_salts", []))
        salt_objects = {}
        for salt_name in all_salt_names:
            salt, _ = ActiveSalt.objects.get_or_create(
                name=salt_name,
                defaults={"common_uses": f"Used in {salt_name} formulations.", "safety_notes": "Consult a pharmacist before combining with other medications."},
            )
            salt_objects[salt_name] = salt

        # --- Products ---
        self.stdout.write("Seeding pharmacy products...")
        created_count = 0
        updated_count = 0
        for item in PRODUCTS:
            cat = categories.get(item["category"])
            brand = brands.get(item["brand"])
            salt_names = item.pop("active_salts", [])
            cat_name = item.pop("category")
            brand_name = item.pop("brand")

            product, created = Product.objects.get_or_create(
                sku=item["sku"],
                defaults={
                    **{k: v for k, v in item.items() if k != "sku"},
                    "slug": slugify(item["name"])[:240],
                    "category": cat,
                    "brand": brand,
                    "is_active": True,
                    "is_demo": False,
                },
            )

            if not created:
                for field, value in item.items():
                    if field not in ("sku",):
                        setattr(product, field, value)
                product.category = cat
                product.brand = brand
                product.is_demo = False
                product.is_active = True
                product.save()
                updated_count += 1
            else:
                created_count += 1

            # Set active salts
            if salt_names:
                salts = [salt_objects[s] for s in salt_names if s in salt_objects]
                product.active_salts.set(salts)

        # --- Hero Banners ---
        self.stdout.write("Seeding hero banners...")
        for banner in BANNERS:
            obj, created = HeroBanner.objects.get_or_create(
                title=banner["title"],
                defaults={**banner, "is_active": True},
            )
            if not created:
                for k, v in banner.items():
                    setattr(obj, k, v)
                obj.is_active = True
                obj.save()

        # --- Coupons ---
        self.stdout.write("Seeding coupons...")
        Coupon.objects.get_or_create(code="CARE10", defaults={"description": "10% off orders over ₹599", "percentage_off": 10, "min_order_value": 599, "max_discount": 300, "is_active": True})
        Coupon.objects.get_or_create(code="HANE200", defaults={"description": "₹200 off orders over ₹1,499", "flat_off": 200, "min_order_value": 1499, "is_active": True})
        Coupon.objects.get_or_create(code="WELLNESS15", defaults={"description": "15% off all wellness & supplements", "percentage_off": 15, "min_order_value": 499, "max_discount": 500, "is_active": True})

        self.stdout.write(self.style.SUCCESS(
            f"Done. Created {created_count} new products, updated {updated_count} existing products. "
            f"{len(categories)} categories, {len(brands)} brands seeded."
        ))

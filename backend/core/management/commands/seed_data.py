from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand

from core.models import (ActiveSalt, Category, Coupon, DrugInteraction, HeroBanner, MedicalBrand,
                         Product, SiteContentCMS, User)


class Command(BaseCommand):
    help = "Seed Hane Pharmacy with demo products, images, offers, CMS content, and local test accounts."

    def handle(self, *args, **options):
        image_sets = {
            "Medicine & First Aid": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=900&q=80",
            "Vitamins & Supplements": "https://images.unsplash.com/photo-1550572017-edd951aa19ed?auto=format&fit=crop&w=900&q=80",
            "Personal Care": "https://images.unsplash.com/photo-1556229010-6c3f2c9ca5f8?auto=format&fit=crop&w=900&q=80",
            "Skin & Hair Care": "https://images.unsplash.com/photo-1598440947619-2c35fc9aa908?auto=format&fit=crop&w=900&q=80",
            "Baby & Mom Care": "https://images.unsplash.com/photo-1544126592-807ade215a0b?auto=format&fit=crop&w=900&q=80",
            "Diabetes Care": "https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?auto=format&fit=crop&w=900&q=80",
            "Health Devices": "https://images.unsplash.com/photo-1584982751601-97dcc096659c?auto=format&fit=crop&w=900&q=80",
            "Ayurveda": "https://images.unsplash.com/photo-1608571423539-e951a50e2b08?auto=format&fit=crop&w=900&q=80",
            "Cold & Immunity": "https://images.unsplash.com/photo-1532187863486-abf9dbad1b69?auto=format&fit=crop&w=900&q=80",
            "Digestive Care": "https://images.unsplash.com/photo-1616671276441-2f2f7c4d8ea1?auto=format&fit=crop&w=900&q=80",
        }
        categories = {}
        for index, (name, image) in enumerate(image_sets.items()):
            categories[name], _ = Category.objects.get_or_create(name=name, defaults={"description": f"Demonstration {name.lower()} catalog.", "image_url": image, "icon": ["HeartPulse", "Pill", "Sparkles", "ScanFace", "Baby", "Activity", "Stethoscope", "Leaf", "ShieldPlus", "CircleGauge"][index], "sort_order": index})

        brands = {}
        for index, name in enumerate(["Himalaya", "Cipla", "Sun Pharma", "Abbott", "Dabur", "Dr. Reddy's", "CeraVe", "Zandu", "Dettol", "Accu-Chek", "Mamaearth", "HealthKart"]):
            brands[name], _ = MedicalBrand.objects.get_or_create(
                name=name,
                defaults={
                    "logo_url": f"https://placehold.co/360x180/ECFDF5/0F766E?text={name.replace(' ', '+')}",
                    "offer_text": "Featured Hane offer",
                    "sort_order": index,
                    "is_featured": True,
                },
            )

        salt_names = ["Paracetamol", "Ibuprofen", "Cetirizine", "Amoxicillin", "Azithromycin", "Metformin", "Atorvastatin", "Pantoprazole", "Vitamin D3", "Calcium Carbonate", "Ashwagandha", "Omega 3", "Salicylic Acid", "Ferrous Ascorbate", "ORS"]
        salts = {name: ActiveSalt.objects.get_or_create(name=name, defaults={"common_uses": "Catalogue reference; consult a healthcare professional for medicine advice."})[0] for name in salt_names}
        # Interaction data must come from a reviewed clinical source. Do not fabricate interactions.

        base_products = [
            ("Paracetamol Relief", "Paracetamol", "Medicine & First Aid", "Sun Pharma", "otc"), ("Ibuprofen Comfort", "Ibuprofen", "Medicine & First Aid", "Cipla", "otc"),
            ("Cetirizine Allergy Care", "Cetirizine", "Cold & Immunity", "Dr. Reddy's", "otc"), ("Amoxicillin Care", "Amoxicillin", "Medicine & First Aid", "Cipla", "rx"),
            ("Azithromycin Care", "Azithromycin", "Medicine & First Aid", "Sun Pharma", "rx"), ("Metformin Balance", "Metformin", "Diabetes Care", "Abbott", "rx"),
            ("Atorvastatin Heart Care", "Atorvastatin", "Diabetes Care", "Dr. Reddy's", "rx"), ("Pantoprazole Digest Ease", "Pantoprazole", "Digestive Care", "Cipla", "rx"),
            ("Vitamin D3 Daily", "Vitamin D3", "Vitamins & Supplements", "HealthKart", "wellness"), ("Calcium Strong", "Calcium Carbonate", "Vitamins & Supplements", "Abbott", "wellness"),
            ("Ashwagandha Calm", "Ashwagandha", "Ayurveda", "Himalaya", "wellness"), ("Omega 3 Heart", "Omega 3", "Vitamins & Supplements", "HealthKart", "wellness"),
            ("Salicylic Clear Face Wash", "Salicylic Acid", "Skin & Hair Care", "CeraVe", "otc"), ("Iron Plus", "Ferrous Ascorbate", "Vitamins & Supplements", "Sun Pharma", "wellness"),
            ("ORS Hydration", "ORS", "Digestive Care", "Dabur", "otc"), ("Neem Purifying Face Wash", "Ashwagandha", "Skin & Hair Care", "Himalaya", "wellness"),
            ("Gentle Baby Lotion", "Vitamin D3", "Baby & Mom Care", "Mamaearth", "wellness"), ("Digital Thermometer", "Paracetamol", "Health Devices", "Accu-Chek", "otc"),
            ("Herbal Cough Syrup", "Ashwagandha", "Cold & Immunity", "Zandu", "otc"), ("Antiseptic Liquid", "Cetirizine", "Personal Care", "Dettol", "otc"),
            ("Protein Daily Mix", "Omega 3", "Vitamins & Supplements", "HealthKart", "wellness"), ("Hand Sanitizer", "Cetirizine", "Personal Care", "Dettol", "otc"),
            ("Baby Diaper Care", "Vitamin D3", "Baby & Mom Care", "Mamaearth", "wellness"), ("Blood Glucose Strips", "Metformin", "Diabetes Care", "Accu-Chek", "otc"),
            ("Herbal Digestive Drops", "ORS", "Ayurveda", "Dabur", "wellness"),
        ]
        packs = ["Demo variant A", "Demo variant B", "Demo variant C", "Demo variant D"]
        created = 0
        for base_index, (name, salt, category, brand, product_type) in enumerate(base_products):
            for pack_index, pack in enumerate(packs):
                number = base_index * len(packs) + pack_index + 1
                title = f"DEMO {name} - {pack}"
                price = Decimal(45 + (number * 13) % 480)
                image_url = f"/products/hane-{number:03d}.svg"
                product, new_product = Product.objects.get_or_create(sku=f"HANE-{number:03d}", defaults={
                    "name": title, "category": categories[category], "brand": brands[brand], "product_type": product_type,
                    "strength": "", "dosage_form": "", "pack_size": pack,
                    "description": "DEMONSTRATION ITEM ONLY. This is fictional catalog data, not a product listing or medical information. Do not use for dispensing.",
                    "usage_instructions": "", "warnings": "Demonstration data only. No clinical information has been verified.",
                    "price": price, "mrp": (price * Decimal("1.25")).quantize(Decimal(".01")), "tax_rate": Decimal("5.00"), "stock_quantity": 15 + (number * 7) % 120,
                    "image_url": image_url, "is_active": True, "is_featured": number <= 24, "is_trending": number % 4 == 0, "rating": Decimal("0.0"), "review_count": 0,
                })
                if not new_product and product.image_url != image_url:
                    product.image_url = image_url
                    product.save(update_fields=["image_url", "updated_at"])
                # Seed only a catalog-safe salt reference; strength remains blank until professionally verified.
                if salt in salts:
                    product.active_salts.set([salts[salt]])
                created += 1

        HeroBanner.objects.get_or_create(title="Care for every day", defaults={"subtitle": "Explore our demonstration pharmacy and wellness catalog.", "cta_label": "Shop medicines", "cta_url": "/shop", "image_url": "https://images.unsplash.com/photo-1505751172876-fa1923c5c528?auto=format&fit=crop&w=1600&q=85", "background_color": "#ECFDF5", "sort_order": 1, "is_active": True})
        HeroBanner.objects.get_or_create(title="Wellness made simple", defaults={"subtitle": "Explore demonstration offers on wellness and family essentials.", "cta_label": "See offers", "cta_url": "/shop?ordering=price", "image_url": "https://images.unsplash.com/photo-1600185365483-26d7a4cc7519?auto=format&fit=crop&w=1600&q=85", "background_color": "#F3E8FF", "sort_order": 2, "is_active": True})
        Coupon.objects.get_or_create(code="HANE200", defaults={"description": "₹200 off orders over ₹1,499", "flat_off": 200, "min_order_value": 1499, "is_active": True})
        Coupon.objects.get_or_create(code="CARE10", defaults={"description": "10% off orders over ₹599", "percentage_off": 10, "min_order_value": 599, "max_discount": 300, "is_active": True})
        cms = {
            "about-us": ("about", "Care you can count on", "Hane Pharmacy makes everyday health shopping clear, convenient, and pharmacist-aware.", {"mission": "Make responsible healthcare shopping more accessible.", "license_note": "Add your pharmacy license details in the admin panel before production.", "faqs": [{"q": "Do I need a prescription?", "a": "Prescription-only medicines require pharmacist approval."}, {"q": "How can I track an order?", "a": "Use the tracking page with your HANE order number."}]}),
            "contact-details": ("contact", "Contact Hane Pharmacy", "Our care team is here to help.", {"phone": "+91 90000 00000", "email": "care@hanepharmacy.example", "address": "Your pharmacy address, India", "hours": "Mon–Sat, 9 AM–7 PM"}),
            "privacy-policy": ("legal", "Privacy Policy", "Hane Pharmacy uses account and order information only to provide and improve services. Replace this draft with advice appropriate to your business before launch.", {}),
            "terms": ("legal", "Terms & Conditions", "By shopping with Hane Pharmacy, customers agree to provide accurate information and follow prescription verification requirements. Replace this draft with reviewed legal terms before launch.", {}),
            "footer": ("global", "Hane Pharmacy", "Health essentials with care.", {"social": {"instagram": "https://instagram.com", "facebook": "https://facebook.com", "linkedin": "https://linkedin.com", "youtube": "https://youtube.com"}, "columns": [{"title": "Hane Pharmacy", "links": [["About us", "/about"], ["FAQs", "/about#faqs"], ["Contact us", "/contact"]]}, {"title": "Shop", "links": [["All products", "/shop"], ["Categories", "/categories"], ["Track order", "/track-order"]]}, {"title": "Policies", "links": [["Privacy policy", "/privacy-policy"], ["Terms & conditions", "/terms"]]}]}),
        }
        for key, (page, title, body, data) in cms.items():
            SiteContentCMS.objects.get_or_create(key=key, defaults={"page": page, "title": title, "body": body, "data": data, "is_published": True})

        if settings.DEBUG:
            accounts = [("admin@hanepharmacy.test", "Admin", User.Role.ADMIN, True, True), ("pharmacist@hanepharmacy.test", "Pharmacist", User.Role.PHARMACIST, True, False), ("customer@hanepharmacy.test", "Customer", User.Role.CUSTOMER, False, False)]
            for email, first_name, role, staff, superuser in accounts:
                user, was_created = User.objects.get_or_create(email=email, defaults={"first_name": first_name, "role": role, "is_email_verified": True, "is_staff": staff, "is_superuser": superuser})
                if was_created: user.set_password("HaneDemo@123"); user.save()
            self.stdout.write(self.style.SUCCESS(f"Seeded or retained {created} demo product records, {len(categories)} categories, {len(brands)} demo brands. Test password: HaneDemo@123"))
        else:
            self.stdout.write(self.style.SUCCESS(f"Seeded or retained {created} demo product records, {len(categories)} categories, {len(brands)} demo brands."))
            self.stdout.write(self.style.WARNING("DEBUG=False: predictable local test accounts were not created."))
        self.stdout.write(self.style.WARNING("Demo catalog data is not clinically verified and must not be used for real dispensing."))

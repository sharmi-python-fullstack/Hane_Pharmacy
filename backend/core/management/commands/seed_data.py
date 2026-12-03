import json
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils.text import slugify

from core.models import Category, Coupon, HeroBanner, MedicalBrand, Product, SiteContentCMS, User


class Command(BaseCommand):
    help = "Seed Hane Pharmacy with sourced personal-care listings, offers, CMS content, and local test accounts."

    def handle(self, *args, **options):
        Product.objects.get_or_create(
            sku=Product.TEST_RX_SKU,
            defaults={
                "name": "Prescription checkout test item",
                "slug": "prescription-checkout-test-item",
                "product_type": Product.ProductType.RX,
                "price": Decimal("10.00"),
                "mrp": Decimal("10.00"),
                "stock_quantity": 1000,
                "is_demo": False,
                "image_url": "/products/hane-001.svg",
                "description": "Fictional item for testing prescription review and Razorpay sandbox checkout. Use a sample image with fictional details. No medicine is supplied or dispatched.",
            },
        )
        catalog_path = (
            Path(__file__).resolve().parents[4]
            / "frontend"
            / "public"
            / "products"
            / "open-beauty-facts-catalog.json"
        )
        with catalog_path.open(encoding="utf-8") as catalog_file:
            catalog = json.load(catalog_file)
        if len(catalog) != 100:
            raise CommandError(f"Expected 100 sourced catalog entries, found {len(catalog)}.")

        category_icons = {
            "Face & Skin Care": "ScanFace",
            "Hair Care": "Sparkles",
            "Body Care": "HeartPulse",
            "Sun Care": "Sun",
            "Oral Care": "Smile",
            "Baby Care": "Baby",
        }
        category_images = {}
        for item in catalog:
            category_images.setdefault(item["category"], item["image_path"])

        categories = {}
        for index, (name, image) in enumerate(category_images.items()):
            category, _ = Category.objects.get_or_create(
                name=name,
                defaults={
                    "description": f"Community-sourced {name.lower()} listings. Verify details before sale.",
                    "image_url": image,
                    "icon": category_icons[name],
                    "sort_order": index,
                },
            )
            if not category.image_url or category.image_url.startswith("/products/hane-"):
                category.image_url = image
            category.is_active = True
            category.save(update_fields=["image_url", "is_active", "updated_at"])
            categories[name] = category

        demo_skus = [f"HANE-{number:03d}" for number in range(1, 101)]
        old_category_names = [
            "Medicine & First Aid", "Vitamins & Supplements", "Personal Care", "Skin & Hair Care",
            "Baby & Mom Care", "Diabetes Care", "Health Devices", "Ayurveda", "Cold & Immunity", "Digestive Care",
        ]
        for category in Category.objects.filter(name__in=old_category_names).exclude(name__in=category_images):
            has_other_active_products = category.products.filter(is_active=True).exclude(sku__in=demo_skus).exists()
            if not has_other_active_products:
                category.is_active = False
                category.save(update_fields=["is_active", "updated_at"])

        demo_brand_names = [
            "Hane Care", "Hane Wellness", "MintLeaf Labs", "ClearSpring", "VitaHarbor", "TinyBloom",
            "GlucoGuide", "PureKind", "HomeHealth", "NatureNest", "BrightSkin", "DailyWell",
        ]
        MedicalBrand.objects.filter(name__in=demo_brand_names).update(is_featured=False)
        brands = {}
        for item in catalog:
            brand_name = item["brand"][:120]
            brand_key = brand_name.casefold()
            if brand_key not in brands:
                brand, _ = MedicalBrand.objects.get_or_create(
                    name=brand_name,
                    defaults={
                        "slug": f"{slugify(brand_name)[:35]}-{item['code']}",
                        "sort_order": len(brands),
                        "is_featured": len(brands) < 12,
                    },
                )
                brands[brand_key] = brand

        Product.objects.filter(sku__in=demo_skus, name__startswith="DEMO ").update(
            is_active=False,
            is_demo=True,
            stock_quantity=0,
        )

        created = 0
        for number, item in enumerate(catalog, start=1):
            name = item["name"]
            brand_name = item["brand"][:120]
            category_name = item["category"]
            price = Decimal(99 + (number * 17) % 700)
            sku = f"OBF-{item['code']}"
            description = (
                f"{name} by {brand_name}. This personal-care listing is sourced from a community-maintained "
                "product entry and has not been independently verified. Demo catalog only: verify product "
                "identity, packaging/photo rights, price, tax, and stock before offering it for sale."
            )
            Product.objects.get_or_create(
                sku=sku,
                defaults={
                    "name": name,
                    "slug": f"{slugify(name)[:235]}-{item['code']}",
                    "category": categories[category_name],
                    "brand": brands[brand_name.casefold()],
                    "product_type": Product.ProductType.WELLNESS,
                    "description": description,
                    "warnings": (
                        "Demo listing. Product information and photo may be inaccurate; verify product identity "
                        "and image rights. Price, tax, and stock are placeholders. Set is_demo to false only "
                        "after review. No medical claims have been verified."
                    ),
                    "price": price,
                    "mrp": price,
                    "tax_rate": Decimal("0.00"),
                    "stock_quantity": 0,
                    "image_url": item["image_path"],
                    "source_url": item["source_url"],
                    "image_license": item["image_license"],
                    "is_demo": True,
                    "is_active": True,
                    "is_featured": number <= 16,
                    "is_trending": number % 8 == 0,
                    "rating": Decimal("0.0"),
                    "review_count": 0,
                },
            )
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
            "site-copy": ("global", "Storefront text", "", {
                "navigation": {"shop": "Shop", "categories": "Categories", "prescription": "Upload prescription", "track_order": "Track order", "offers": "Offers", "admin": "Admin panel"},
                "announcement": {"delivery": "Free delivery over ₹499", "offers": "Explore today's offers", "rx": "Pharmacist-reviewed prescription orders"},
                "search": {"placeholder": "Search personal care, wellness & more", "button": "Search"},
                "shop": {
                    "title": "Personal-care & wellness essentials",
                    "description": "Browse community-sourced personal-care listings. Verify product details, pricing, and stock before sale.",
                    "search_placeholder": "Search product, category, or brand",
                    "search_button": "Search",
                },
                "home": {
                    "hero_eyebrow": "Hane health essentials",
                    "symptom_placeholder": "Search a symptom or product, e.g. mild fever and body ache",
                    "symptom_button": "Find safe OTC options",
                    "quick_prescription_title": "Upload a prescription", "quick_prescription_body": "Pharmacist review before dispatch",
                    "quick_delivery_title": "Fast, careful delivery", "quick_delivery_body": "Track every order live",
                    "quick_safety_title": "Medicine safety", "quick_safety_body": "Check duplicate active ingredients",
                    "quick_help_title": "Need help?", "quick_help_body": "Ask our care assistant",
                    "offers_title": "Today’s offers", "offers_action": "View all offers",
                    "categories_title": "Shop by health category", "categories_action": "View categories",
                    "featured_title": "Featured care picks", "featured_action": "Shop all",
                    "prescription_title": "Upload once. Let a pharmacist review with care.",
                    "prescription_body": "Our AI-assisted scanner can identify catalog matches; a qualified pharmacist still makes the final Rx approval decision.",
                    "prescription_cta": "Upload prescription", "brands_title": "Popular medical brands",
                    "brands_action": "Browse products", "trending_title": "Trending now", "trending_action": "See all",
                    "trust_delivery_title": "Delivery you can follow", "trust_delivery_body": "Live tracking and status emails",
                    "trust_rx_title": "Pharmacist-aware care", "trust_rx_body": "Rx review before dispatch",
                    "trust_products_title": "Sourced catalog entries", "trust_products_body": "Review product details before sale",
                },
                "newsletter": {
                    "eyebrow": "WELLNESS NOTES", "title": "Simple health updates, useful offers.",
                    "body": "Subscribe for Hane Pharmacy news. One-click unsubscribe is included in every email.",
                    "placeholder": "you@example.com", "button": "Subscribe",
                },
                "footer": {"copyright": "", "payment_note": "Secure payments via Razorpay"},
            }),
        }
        for key, (page, title, body, data) in cms.items():
            content, created = SiteContentCMS.objects.get_or_create(
                key=key,
                defaults={"page": page, "title": title, "body": body, "data": data, "is_published": True},
            )
            if key != "site-copy" or created:
                continue
            updated_data = dict(content.data)
            copy_updates = [
                ("search", "placeholder", "Search medicines, wellness & more", "Search personal care, wellness & more"),
                ("shop", "title", "Medicines & wellness essentials", "Personal-care & wellness essentials"),
                ("shop", "description", "Explore our catalog with clear pricing, stock, and prescription labels.", "Browse community-sourced personal-care listings. Verify product details, pricing, and stock before sale."),
                ("shop", "search_placeholder", "Search medicine, salt, brand or wellness care", "Search product, category, or brand"),
                ("home", "trust_products_title", "Authentic products", "Sourced catalog entries"),
                ("home", "trust_products_body", "Trusted brand catalog", "Review product details before sale"),
            ]
            changed = False
            for section, field, old_value, new_value in copy_updates:
                section_data = updated_data.get(section)
                if isinstance(section_data, dict) and section_data.get(field) == old_value:
                    section_data = dict(section_data)
                    section_data[field] = new_value
                    updated_data[section] = section_data
                    changed = True
            if changed:
                content.data = updated_data
                content.save(update_fields=["data", "updated_at"])

        if settings.DEBUG:
            accounts = [("admin@hanepharmacy.test", "Admin", User.Role.ADMIN, True, True), ("pharmacist@hanepharmacy.test", "Pharmacist", User.Role.PHARMACIST, True, False), ("customer@hanepharmacy.test", "Customer", User.Role.CUSTOMER, False, False)]
            for email, first_name, role, staff, superuser in accounts:
                user, was_created = User.objects.get_or_create(email=email, defaults={"first_name": first_name, "role": role, "is_email_verified": True, "is_staff": staff, "is_superuser": superuser})
                if was_created: user.set_password("HaneDemo@123"); user.save()
            self.stdout.write(self.style.SUCCESS(f"Seeded or retained {created} sourced demo product records, {len(categories)} categories, {len(brands)} product brands. Test password: HaneDemo@123"))
        else:
            self.stdout.write(self.style.SUCCESS(f"Seeded or retained {created} sourced demo product records, {len(categories)} categories, {len(brands)} product brands."))
            self.stdout.write(self.style.WARNING("DEBUG=False: predictable local test accounts were not created."))
        self.stdout.write(self.style.WARNING("Catalog details, prices, tax, inventory, and image rights require review before sale."))

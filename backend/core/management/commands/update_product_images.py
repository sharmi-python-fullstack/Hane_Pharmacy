"""
Management command to update all active products with unique real pharmaceutical images.
Run with: python manage.py update_product_images
"""
from django.core.management.base import BaseCommand
from core.models import Product, Category, HeroBanner


PRODUCT_IMAGES = {
    "paracetamol": "https://images.unsplash.com/photo-1626716493137-b67fe9501e76?auto=format&fit=crop&w=400&q=80",
    "ibuprofen": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=400&q=80",
    "cetirizine": "https://images.unsplash.com/photo-1550572017-4fcdbb59cc32?auto=format&fit=crop&w=400&q=80",
    "omeprazole": "https://images.unsplash.com/photo-1587854692152-cbe660dbde88?auto=format&fit=crop&w=400&q=80",
    "amoxicillin": "https://images.unsplash.com/photo-1471864190281-a93a3070b6de?auto=format&fit=crop&w=400&q=80",
    "metformin": "https://images.unsplash.com/photo-1576091160550-2173dba999ef?auto=format&fit=crop&w=400&q=80",
    "vitamin c": "https://images.unsplash.com/photo-1619634012949-5b6c10c5a1f2?auto=format&fit=crop&w=400&q=80",
    "vitamin d": "https://images.unsplash.com/photo-1612528648469-1f24318d5bac?auto=format&fit=crop&w=400&q=80",
    "multivitamin": "https://images.unsplash.com/photo-1517093728277-66b6f944a1c0?auto=format&fit=crop&w=400&q=80",
    "omega-3": "https://images.unsplash.com/photo-1584305574647-0cc949a2bb9f?auto=format&fit=crop&w=400&q=80",
    "omega 3": "https://images.unsplash.com/photo-1584305574647-0cc949a2bb9f?auto=format&fit=crop&w=400&q=80",
    "fish oil": "https://images.unsplash.com/photo-1584305574647-0cc949a2bb9f?auto=format&fit=crop&w=400&q=80",
    "probiotics": "https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?auto=format&fit=crop&w=400&q=80",
    "zinc": "https://images.unsplash.com/photo-1565680018434-b513d5e5fd47?auto=format&fit=crop&w=400&q=80",
    "antacid": "https://images.unsplash.com/photo-1555661059-7e657e0aa36c?auto=format&fit=crop&w=400&q=80",
    "cough": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=400&q=80",
    "electrolyte": "https://images.unsplash.com/photo-1543331858-e1b81ccc68ae?auto=format&fit=crop&w=400&q=80",
    "rehydration": "https://images.unsplash.com/photo-1543331858-e1b81ccc68ae?auto=format&fit=crop&w=400&q=80",
    "default": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=400&q=80",
}

CATEGORY_IMAGES = {
    "fever": "https://images.unsplash.com/photo-1626716493137-b67fe9501e76?auto=format&fit=crop&w=400&q=80",
    "pain": "https://images.unsplash.com/photo-1626716493137-b67fe9501e76?auto=format&fit=crop&w=400&q=80",
    "allergy": "https://images.unsplash.com/photo-1550572017-4fcdbb59cc32?auto=format&fit=crop&w=400&q=80",
    "cold": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=400&q=80",
    "cough": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=400&q=80",
    "vitamin": "https://images.unsplash.com/photo-1517093728277-66b6f944a1c0?auto=format&fit=crop&w=400&q=80",
    "supplement": "https://images.unsplash.com/photo-1517093728277-66b6f944a1c0?auto=format&fit=crop&w=400&q=80",
    "wellness": "https://images.unsplash.com/photo-1584305574647-0cc949a2bb9f?auto=format&fit=crop&w=400&q=80",
    "digestive": "https://images.unsplash.com/photo-1587854692152-cbe660dbde88?auto=format&fit=crop&w=400&q=80",
    "diabetes": "https://images.unsplash.com/photo-1576091160550-2173dba999ef?auto=format&fit=crop&w=400&q=80",
    "antibiotic": "https://images.unsplash.com/photo-1471864190281-a93a3070b6de?auto=format&fit=crop&w=400&q=80",
    "skin": "https://images.unsplash.com/photo-1556228453-efd6c1ff04f6?auto=format&fit=crop&w=400&q=80",
    "hair": "https://images.unsplash.com/photo-1522337360788-8b13dee7a37e?auto=format&fit=crop&w=400&q=80",
    "oral": "https://images.unsplash.com/photo-1555661059-7e657e0aa36c?auto=format&fit=crop&w=400&q=80",
    "dental": "https://images.unsplash.com/photo-1555661059-7e657e0aa36c?auto=format&fit=crop&w=400&q=80",
    "baby": "https://images.unsplash.com/photo-1555661059-7e657e0aa36c?auto=format&fit=crop&w=400&q=80",
    "immunity": "https://images.unsplash.com/photo-1619634012949-5b6c10c5a1f2?auto=format&fit=crop&w=400&q=80",
    "default": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=400&q=80",
}

BANNERS = [
    {
        "title": "Your health, delivered with care",
        "subtitle": "Prescription medicines, wellness essentials and pharmacist support — all in one trusted pharmacy.",
        "cta_label": "Shop medicines",
        "cta_url": "/shop",
        "image_url": "https://images.unsplash.com/photo-1626716493137-b67fe9501e76?auto=format&fit=crop&w=1600&q=85",
        "background_color": "#ECFDF5",
        "sort_order": 1,
    },
    {
        "title": "Vitamins & Wellness essentials",
        "subtitle": "Explore curated wellness products, vitamins, and supplements for a healthier you.",
        "cta_label": "Explore wellness",
        "cta_url": "/shop?type=wellness",
        "image_url": "https://images.unsplash.com/photo-1517093728277-66b6f944a1c0?auto=format&fit=crop&w=1600&q=85",
        "background_color": "#F0FDF4",
        "sort_order": 2,
    },
    {
        "title": "Fast relief, trusted medicines",
        "subtitle": "OTC medicines for pain, fever, allergies and more. No prescription needed.",
        "cta_label": "Shop OTC",
        "cta_url": "/shop?type=otc",
        "image_url": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=1600&q=85",
        "background_color": "#FFF7ED",
        "sort_order": 3,
    },
    {
        "title": "Upload your prescription",
        "subtitle": "A licensed pharmacist reviews every Rx order before dispatch. Safe, simple, and fully secure.",
        "cta_label": "Upload prescription",
        "cta_url": "/account?tab=prescriptions",
        "image_url": "https://images.unsplash.com/photo-1576091160550-2173dba999ef?auto=format&fit=crop&w=1600&q=85",
        "background_color": "#EFF6FF",
        "sort_order": 4,
    },
]


class Command(BaseCommand):
    help = 'Update all products, categories, and banners with real pharmaceutical images'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('\n=== Updating Product Images ===\n'))

        # 1. Update products
        products = Product.objects.filter(is_active=True, is_demo=False)
        updated_products = 0
        for product in products:
            name_lower = product.name.lower()
            matched_url = PRODUCT_IMAGES["default"]
            for key, url in PRODUCT_IMAGES.items():
                if key in name_lower:
                    matched_url = url
                    break
            if product.image_url != matched_url:
                product.image_url = matched_url
                product.save(update_fields=["image_url", "updated_at"])
                updated_products += 1
                self.stdout.write(f'  ✅ Product: {product.name}')

        self.stdout.write(self.style.SUCCESS(f'\nUpdated {updated_products} products\n'))

        # 2. Update categories
        self.stdout.write(self.style.SUCCESS('=== Updating Category Images ===\n'))
        categories = Category.objects.filter(is_active=True)
        updated_cats = 0
        for cat in categories:
            name_lower = cat.name.lower()
            matched_url = CATEGORY_IMAGES["default"]
            for key, url in CATEGORY_IMAGES.items():
                if key in name_lower:
                    matched_url = url
                    break
            cat.image_url = matched_url
            cat.save(update_fields=["image_url"])
            updated_cats += 1
            self.stdout.write(f'  ✅ Category: {cat.name}')

        self.stdout.write(self.style.SUCCESS(f'\nUpdated {updated_cats} categories\n'))

        # 3. Update banners
        self.stdout.write(self.style.SUCCESS('=== Updating Hero Banners ===\n'))
        HeroBanner.objects.all().delete()
        for b in BANNERS:
            HeroBanner.objects.create(**b)
            self.stdout.write(f'  ✅ Banner: {b["title"][:50]}')

        self.stdout.write(self.style.SUCCESS(f'\nCreated {len(BANNERS)} banners\n'))
        self.stdout.write(self.style.SUCCESS('=== All images updated successfully! ===\n'))

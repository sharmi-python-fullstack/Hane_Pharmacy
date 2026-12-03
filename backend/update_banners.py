"""Update or create hero banners with real pharmaceutical images"""
import os
import django

os.environ['DJANGO_SETTINGS_MODULE'] = 'hane_pharmacy.settings'
django.setup()

from core.models import HeroBanner

# Delete existing banners and recreate
HeroBanner.objects.all().delete()

BANNERS = [
    {
        "title": "Your health, delivered with care",
        "subtitle": "Prescription medicines, wellness essentials and pharmacist support — all in one trusted pharmacy.",
        "cta_label": "Shop medicines",
        "cta_url": "/shop",
        "image_url": "https://images.unsplash.com/photo-1626716493137-b67fe9501e76?auto=format&fit=crop&w=1600&q=85",
        "background_color": "#ECFDF5",
        "sort_order": 1,
        "is_active": True,
    },
    {
        "title": "Vitamins & Wellness essentials",
        "subtitle": "Explore curated wellness products, vitamins, supplements and everyday care essentials for a healthier you.",
        "cta_label": "Explore wellness",
        "cta_url": "/shop?type=wellness",
        "image_url": "https://images.unsplash.com/photo-1517093728277-66b6f944a1c0?auto=format&fit=crop&w=1600&q=85",
        "background_color": "#F0FDF4",
        "sort_order": 2,
        "is_active": True,
    },
    {
        "title": "Fast relief, trusted medicines",
        "subtitle": "OTC medicines for pain, fever, allergies, cough and more. No prescription needed. Doorstep delivery.",
        "cta_label": "Shop OTC",
        "cta_url": "/shop?type=otc",
        "image_url": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=1600&q=85",
        "background_color": "#FFF7ED",
        "sort_order": 3,
        "is_active": True,
    },
    {
        "title": "Upload your prescription",
        "subtitle": "A licensed pharmacist reviews every Rx order before dispatch. Safe, simple, and fully secure.",
        "cta_label": "Upload prescription",
        "cta_url": "/account?tab=prescriptions",
        "image_url": "https://images.unsplash.com/photo-1576091160550-2173dba999ef?auto=format&fit=crop&w=1600&q=85",
        "background_color": "#EFF6FF",
        "sort_order": 4,
        "is_active": True,
    },
]

for b in BANNERS:
    HeroBanner.objects.create(**b)
    print(f"✅ Created banner: {b['title'][:50]}")

print(f"\n✅ Total banners: {HeroBanner.objects.count()}")

"""Update categories with real images"""
import os
import django

os.environ['DJANGO_SETTINGS_MODULE'] = 'hane_pharmacy.settings'
django.setup()

from core.models import Category

# Real Unsplash images for each category
CATEGORY_IMAGES = {
    "pain": "https://images.unsplash.com/photo-1626716493137-b67fe9501e76?auto=format&fit=crop&w=400&q=80",
    "fever": "https://images.unsplash.com/photo-1626716493137-b67fe9501e76?auto=format&fit=crop&w=400&q=80",
    "allergy": "https://images.unsplash.com/photo-1550572017-4fcdbb59cc32?auto=format&fit=crop&w=400&q=80",
    "cold": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=400&q=80",
    "cough": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=400&q=80",
    "vitamin": "https://images.unsplash.com/photo-1517093728277-66b6f944a1c0?auto=format&fit=crop&w=400&q=80",
    "supplement": "https://images.unsplash.com/photo-1517093728277-66b6f944a1c0?auto=format&fit=crop&w=400&q=80",
    "wellness": "https://images.unsplash.com/photo-1584305574647-0cc949a2bb9f?auto=format&fit=crop&w=400&q=80",
    "digestive": "https://images.unsplash.com/photo-1587854692152-cbe660dbde88?auto=format&fit=crop&w=400&q=80",
    "gastro": "https://images.unsplash.com/photo-1587854692152-cbe660dbde88?auto=format&fit=crop&w=400&q=80",
    "diabetes": "https://images.unsplash.com/photo-1576091160550-2173dba999ef?auto=format&fit=crop&w=400&q=80",
    "antibiotic": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=400&q=80",
    "skin": "https://images.unsplash.com/photo-1556228453-efd6c1ff04f6?auto=format&fit=crop&w=400&q=80",
    "personal": "https://images.unsplash.com/photo-1556228453-efd6c1ff04f6?auto=format&fit=crop&w=400&q=80",
    "heart": "https://images.unsplash.com/photo-1584305574647-0cc949a2bb9f?auto=format&fit=crop&w=400&q=80",
    "immunity": "https://images.unsplash.com/photo-1619634012949-5b6c10c5a1f2?auto=format&fit=crop&w=400&q=80",
    "eye": "https://images.unsplash.com/photo-1587854692152-cbe660dbde88?auto=format&fit=crop&w=400&q=80",
    "ear": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=400&q=80",
    "prescription": "https://images.unsplash.com/photo-1576091160550-2173dba999ef?auto=format&fit=crop&w=400&q=80",
    "otc": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=400&q=80",
    "baby": "https://images.unsplash.com/photo-1555661059-7e657e0aa36c?auto=format&fit=crop&w=400&q=80",
    "mother": "https://images.unsplash.com/photo-1555661059-7e657e0aa36c?auto=format&fit=crop&w=400&q=80",
    "nutrition": "https://images.unsplash.com/photo-1517093728277-66b6f944a1c0?auto=format&fit=crop&w=400&q=80",
    "protein": "https://images.unsplash.com/photo-1517093728277-66b6f944a1c0?auto=format&fit=crop&w=400&q=80",
    "mental": "https://images.unsplash.com/photo-1584305574647-0cc949a2bb9f?auto=format&fit=crop&w=400&q=80",
    "sleep": "https://images.unsplash.com/photo-1584305574647-0cc949a2bb9f?auto=format&fit=crop&w=400&q=80",
    "joint": "https://images.unsplash.com/photo-1626716493137-b67fe9501e76?auto=format&fit=crop&w=400&q=80",
    "bone": "https://images.unsplash.com/photo-1612528648469-1f24318d5bac?auto=format&fit=crop&w=400&q=80",
    "hair": "https://images.unsplash.com/photo-1556228453-efd6c1ff04f6?auto=format&fit=crop&w=400&q=80",
    "oral": "https://images.unsplash.com/photo-1555661059-7e657e0aa36c?auto=format&fit=crop&w=400&q=80",
    "dental": "https://images.unsplash.com/photo-1555661059-7e657e0aa36c?auto=format&fit=crop&w=400&q=80",
    "default": "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=400&q=80",
}

print("\n--- Updating Category Images ---")
categories = Category.objects.filter(is_active=True)
print(f"Found {categories.count()} active categories\n")

updated = 0
for cat in categories:
    name_lower = cat.name.lower()
    matched_img = CATEGORY_IMAGES["default"]
    for key, img in CATEGORY_IMAGES.items():
        if key in name_lower:
            matched_img = img
            break
    
    if not cat.image_url or cat.image_url == matched_img:
        # Always update to ensure best image
        pass
    
    cat.image_url = matched_img
    cat.save(update_fields=["image_url"])
    updated += 1
    print(f"  ✅ {cat.name} → image updated")

print(f"\n✅ Updated {updated} categories!")

print("\n--- Category Summary ---")
for cat in Category.objects.filter(is_active=True).order_by('name'):
    product_count = cat.products.filter(is_active=True, is_demo=False).count()
    print(f"  {cat.name:<40} | Products: {product_count} | Has Image: {'YES' if cat.image_url else 'NO'}")

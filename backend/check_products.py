import os, django
os.environ['DJANGO_SETTINGS_MODULE'] = 'hane_pharmacy.settings'
django.setup()

from core.models import Product

products = Product.objects.filter(is_active=True, is_demo=False).order_by('name')
print(f"\nTotal active real products: {products.count()}\n")
print(f"{'ID':<4} {'Name':<50} {'Type':<10} {'Stock':<8} {'Featured':<10} {'Has Image'}")
print("-" * 100)
for p in products:
    has_img = "YES" if p.image_url else "NO"
    print(f"{p.id:<4} {p.name:<50} {p.product_type:<10} {p.stock_quantity:<8} {str(p.is_featured):<10} {has_img}")
    if p.image_url:
        print(f"     URL: {p.image_url[:80]}")
print()

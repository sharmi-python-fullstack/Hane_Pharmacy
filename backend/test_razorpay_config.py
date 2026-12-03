"""
Test script to verify Razorpay configuration
Run with: python test_razorpay_config.py
"""
import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hane_pharmacy.settings')
django.setup()

from django.conf import settings
from core.models import razorpay_test_ready

print("\n" + "="*60)
print("🔍 RAZORPAY CONFIGURATION TEST")
print("="*60)

print(f"\n✅ RAZORPAY_KEY_ID: {settings.RAZORPAY_KEY_ID[:20]}..." if settings.RAZORPAY_KEY_ID else "❌ RAZORPAY_KEY_ID: Not set")
print(f"✅ RAZORPAY_KEY_SECRET: {'*' * 20}..." if settings.RAZORPAY_KEY_SECRET else "❌ RAZORPAY_KEY_SECRET: Not set")

try:
    test_mode = settings.RAZORPAY_TEST_MODE
    print(f"✅ RAZORPAY_TEST_MODE: {test_mode}")
except AttributeError:
    print("❌ RAZORPAY_TEST_MODE: Not configured (defaulting to False)")
    test_mode = False

print(f"\n📊 Razorpay Test Ready: {'✅ YES' if razorpay_test_ready() else '❌ NO'}")

if settings.RAZORPAY_KEY_ID.startswith("rzp_test_"):
    print("🧪 Using TEST mode keys (safe for development)")
elif settings.RAZORPAY_KEY_ID.startswith("rzp_live_"):
    print("🚨 Using LIVE mode keys (production)")
else:
    print("⚠️  Invalid key format")

print("\n" + "="*60)
print("🎯 CONFIGURATION STATUS")
print("="*60)

if razorpay_test_ready():
    print("✅ Razorpay is ENABLED and ready to use")
    print("✅ TEST_RX product will be visible in shop")
    print("✅ Payment gateway will work for test orders")
    print("\n📝 Test Card Details:")
    print("   Card: 4111 1111 1111 1111")
    print("   Expiry: 12/28 (any future date)")
    print("   CVV: 123")
else:
    print("❌ Razorpay is NOT properly configured")
    print("\n🔧 Fix:")
    print("1. Add valid keys to backend/.env:")
    print("   RAZORPAY_KEY_ID=rzp_test_XXXXXX")
    print("   RAZORPAY_KEY_SECRET=XXXXXX")
    print("   RAZORPAY_TEST_MODE=True")
    print("2. Restart the backend server")

print("\n" + "="*60 + "\n")

from decimal import Decimal

from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import (ActiveSalt, Address, Cart, CartItem, Category, ChatLog, ContactMessage, Coupon,
                     HeroBanner, MedicalBrand, NewsletterSubscriber, Order, OrderItem, PaymentTransaction,
                     Prescription, Product, ProductImage, SiteContentCMS, User)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "email", "first_name", "last_name", "phone", "role", "avatar", "is_email_verified", "marketing_opt_in", "date_joined")
        read_only_fields = ("id", "email", "role", "is_email_verified", "date_joined")


class UserAdminSerializer(serializers.ModelSerializer):
    """Administrator-only user/role editor; customer profile endpoint stays restricted."""
    class Meta:
        model = User
        fields = ("id", "email", "first_name", "last_name", "phone", "role", "is_email_verified", "marketing_opt_in", "is_active", "date_joined")
        read_only_fields = ("id", "email", "date_joined")


class ActiveSaltSerializer(serializers.ModelSerializer):
    class Meta:
        model = ActiveSalt
        fields = "__all__"


class MedicalBrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = MedicalBrand
        fields = "__all__"
        read_only_fields = ("logo",)


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = "__all__"
        read_only_fields = ("image",)


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = "__all__"
        read_only_fields = ("image",)


class ProductListSerializer(serializers.ModelSerializer):
    brand_name = serializers.CharField(source="brand.name", read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)
    active_salts = ActiveSaltSerializer(many=True, read_only=True)
    active_salt_ids = serializers.PrimaryKeyRelatedField(source="active_salts", queryset=ActiveSalt.objects.all(), many=True, write_only=True, required=False)
    discount_percent = serializers.ReadOnlyField()

    class Meta:
        model = Product
        fields = "__all__"
        read_only_fields = ("image",)


class ProductDetailSerializer(ProductListSerializer):
    images = ProductImageSerializer(many=True, read_only=True)


class SiteContentSerializer(serializers.ModelSerializer):
    class Meta:
        model = SiteContentCMS
        fields = "__all__"
        read_only_fields = ("image",)


class HeroBannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = HeroBanner
        fields = "__all__"
        read_only_fields = ("image",)


class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = "__all__"
        read_only_fields = ("user",)


class PrescriptionSerializer(serializers.ModelSerializer):
    reviewed_by_name = serializers.CharField(source="reviewed_by.get_full_name", read_only=True)
    image = serializers.ImageField(write_only=True)

    def validate_image(self, image):
        if image.size > 10 * 1024 * 1024:
            raise serializers.ValidationError("Choose an image no larger than 10 MB.")
        if image.image.format not in {"JPEG", "PNG", "WEBP"}:
            raise serializers.ValidationError("Upload a JPG, PNG, or WebP image.")
        return image

    class Meta:
        model = Prescription
        fields = "__all__"
        read_only_fields = ("user", "status", "ocr_text", "parsed_medicines", "reviewed_by", "reviewed_at", "pharmacist_notes", "expires_on")


class CartItemSerializer(serializers.ModelSerializer):
    product = ProductListSerializer(read_only=True)
    product_id = serializers.PrimaryKeyRelatedField(queryset=Product.objects.filter(is_active=True), source="product", write_only=True)
    subtotal = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = CartItem
        fields = ("id", "product", "product_id", "quantity", "subtotal", "created_at", "updated_at")


class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    subtotal = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = Cart
        fields = ("id", "items", "subtotal", "reminder_sent", "last_activity_at", "checkout_started_at")


class CouponSerializer(serializers.ModelSerializer):
    class Meta:
        model = Coupon
        fields = "__all__"


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = "__all__"


class PaymentTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentTransaction
        # The checkout signature is verification data and should not appear in customer order history.
        exclude = ("razorpay_signature", "raw_response")
        read_only_fields = ("order", "razorpay_order_id", "razorpay_payment_id", "razorpay_signature", "status", "raw_response")


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    user_email = serializers.EmailField(source="user.email", read_only=True)
    payments = PaymentTransactionSerializer(many=True, read_only=True)
    prescription_status = serializers.CharField(source="prescription.status", read_only=True)
    payment_status = serializers.CharField(read_only=True)

    class Meta:
        model = Order
        fields = "__all__"
        read_only_fields = ("order_number", "user", "subtotal", "discount_amount", "tax_amount", "shipping_amount", "total_amount", "rx_approval_required", "pharmacist_approved_by", "pharmacist_approved_at", "delivered_at", "payment_method", "payment_collected_at")


class OrderUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Order.Status.choices, required=False)
    status_note = serializers.CharField(required=False, allow_blank=True)
    tracking_number = serializers.CharField(required=False, allow_blank=True, max_length=120)
    tracking_url = serializers.URLField(required=False, allow_blank=True)
    confirm_cash_collected = serializers.BooleanField(required=False, default=False)


class ContactMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactMessage
        fields = "__all__"
        read_only_fields = ("is_resolved", "admin_note")


class NewsletterSerializer(serializers.ModelSerializer):
    email = serializers.EmailField()
    class Meta:
        model = NewsletterSubscriber
        fields = ("id", "email", "is_active", "created_at")
        read_only_fields = ("id", "is_active", "created_at")


class NewsletterAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = NewsletterSubscriber
        fields = "__all__"


class ChatLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatLog
        fields = "__all__"
        read_only_fields = ("user", "answer", "intent")


class PasswordResetSerializer(serializers.Serializer):
    email = serializers.EmailField()
    code = serializers.CharField(min_length=6, max_length=6)
    password = serializers.CharField(write_only=True, min_length=8)

    def validate_password(self, value):
        validate_password(value)
        return value

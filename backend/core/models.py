import secrets
import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


def razorpay_test_ready():
    return settings.RAZORPAY_KEY_ID.startswith("rzp_test_") and bool(settings.RAZORPAY_KEY_SECRET)


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class EmailUserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("An email address is required")
        user = self.model(email=self.normalize_email(email).lower(), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", "admin")
        if not extra_fields.get("is_staff") or not extra_fields.get("is_superuser"):
            raise ValueError("Superuser must have is_staff and is_superuser set to True")
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    class Role(models.TextChoices):
        CUSTOMER = "customer", "Customer"
        PHARMACIST = "pharmacist", "Pharmacist"
        ADMIN = "admin", "Admin"

    username = None
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CUSTOMER)
    phone = models.CharField(max_length=20, blank=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    is_email_verified = models.BooleanField(default=False)
    marketing_opt_in = models.BooleanField(default=False)
    last_cart_activity = models.DateTimeField(null=True, blank=True)
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    objects = EmailUserManager()

    @property
    def is_staff_member(self):
        return self.role in {self.Role.ADMIN, self.Role.PHARMACIST} or self.is_superuser


class OTPVerification(TimeStampedModel):
    class Purpose(models.TextChoices):
        REGISTER = "register", "Registration"
        PASSWORD_RESET = "password_reset", "Password reset"

    email = models.EmailField(db_index=True)
    purpose = models.CharField(max_length=30, choices=Purpose.choices)
    code = models.CharField(max_length=6)
    pending_data = models.JSONField(default=dict, blank=True)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    consumed_at = models.DateTimeField(null=True, blank=True)

    @classmethod
    def issue(cls, email, purpose, pending_data=None):
        cls.objects.filter(email__iexact=email, purpose=purpose, consumed_at__isnull=True).delete()
        return cls.objects.create(
            email=email.lower(), purpose=purpose, code=f"{secrets.randbelow(1_000_000):06d}",
            pending_data=pending_data or {}, expires_at=timezone.now() + timedelta(minutes=10)
        )

    def is_valid(self, code):
        return not self.consumed_at and self.expires_at >= timezone.now() and self.attempts < 5 and secrets.compare_digest(self.code, str(code))


class SiteContentCMS(TimeStampedModel):
    key = models.SlugField(unique=True, help_text="Stable API key, e.g. about-us or footer-contact")
    page = models.CharField(max_length=80, db_index=True)
    title = models.CharField(max_length=250, blank=True)
    body = models.TextField(blank=True)
    image = models.ImageField(upload_to="cms/", blank=True, null=True)
    image_url = models.URLField(blank=True)
    data = models.JSONField(default=dict, blank=True, help_text="Structured editable content such as FAQ entries")
    is_published = models.BooleanField(default=True)

    def __str__(self):
        return self.key


class HeroBanner(TimeStampedModel):
    title = models.CharField(max_length=160)
    subtitle = models.CharField(max_length=255, blank=True)
    cta_label = models.CharField(max_length=60, default="Shop now")
    cta_url = models.CharField(max_length=255, default="/shop")
    image = models.ImageField(upload_to="banners/", blank=True, null=True)
    image_url = models.URLField(blank=True)
    background_color = models.CharField(max_length=20, default="#ECFDF5")
    text_color = models.CharField(max_length=20, default="#0F172A")
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["sort_order", "-created_at"]


class MedicalBrand(TimeStampedModel):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(unique=True, blank=True)
    logo = models.ImageField(upload_to="brands/", blank=True, null=True)
    logo_url = models.URLField(blank=True)
    website_url = models.URLField(blank=True)
    offer_text = models.CharField(max_length=100, blank=True)
    is_featured = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Category(TimeStampedModel):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="categories/", blank=True, null=True)
    image_url = models.URLField(blank=True)
    icon = models.CharField(max_length=60, default="HeartPulse", help_text="Lucide icon name")
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="children")
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class ActiveSalt(TimeStampedModel):
    name = models.CharField(max_length=160, unique=True)
    slug = models.SlugField(unique=True, blank=True)
    safety_notes = models.TextField(blank=True)
    common_uses = models.TextField(blank=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Product(TimeStampedModel):
    TEST_RX_SKU = "HANE-TEST-RX"

    @property
    def is_test_product(self):
        return self.sku == self.TEST_RX_SKU

    @property
    def can_purchase(self):
        if self.is_test_product:
            return razorpay_test_ready()
        return not self.is_demo

    class ProductType(models.TextChoices):
        OTC = "otc", "OTC"
        RX = "rx", "Prescription only"
        WELLNESS = "wellness", "Wellness"
    name = models.CharField(max_length=220)
    slug = models.SlugField(unique=True, blank=True, max_length=250)
    sku = models.CharField(max_length=50, unique=True)
    brand = models.ForeignKey(MedicalBrand, on_delete=models.SET_NULL, null=True, blank=True, related_name="products")
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name="products")
    active_salts = models.ManyToManyField(ActiveSalt, blank=True, related_name="products")
    product_type = models.CharField(max_length=12, choices=ProductType.choices, default=ProductType.OTC)
    strength = models.CharField(max_length=100, blank=True)
    dosage_form = models.CharField(max_length=80, blank=True)
    pack_size = models.CharField(max_length=80, blank=True)
    description = models.TextField()
    usage_instructions = models.TextField(blank=True)
    warnings = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    mrp = models.DecimalField(max_digits=10, decimal_places=2)
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=5)
    stock_quantity = models.PositiveIntegerField(default=0)
    low_stock_threshold = models.PositiveIntegerField(default=10)
    image = models.ImageField(upload_to="products/", blank=True, null=True)
    image_url = models.URLField(blank=True)
    source_url = models.URLField(blank=True, help_text="Product source page used for catalog attribution")
    image_license = models.CharField(max_length=80, blank=True)
    is_demo = models.BooleanField(
        default=False,
        help_text="Demo or unverified listings cannot be purchased until reviewed by an admin.",
    )
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    is_trending = models.BooleanField(default=False)
    rating = models.DecimalField(max_digits=2, decimal_places=1, default=4.5, validators=[MinValueValidator(0), MaxValueValidator(5)])
    review_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-is_featured", "name"]
        indexes = [models.Index(fields=["slug"]), models.Index(fields=["product_type", "is_active"])]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)[:240]
        super().save(*args, **kwargs)

    @property
    def discount_percent(self):
        if not self.mrp or self.mrp <= self.price:
            return 0
        return round(((self.mrp - self.price) / self.mrp) * 100)


class ProductImage(TimeStampedModel):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="products/gallery/", blank=True, null=True)
    image_url = models.URLField(blank=True)
    alt_text = models.CharField(max_length=160, blank=True)
    sort_order = models.PositiveIntegerField(default=0)


class Address(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="addresses")
    label = models.CharField(max_length=50, default="Home")
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    line1 = models.CharField(max_length=255)
    line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    country = models.CharField(max_length=80, default="India")
    is_default = models.BooleanField(default=False)


class Prescription(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending review"
        PROCESSING = "processing", "AI processing"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="prescriptions")
    image = models.ImageField(upload_to="prescriptions/", blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    ocr_text = models.TextField(blank=True)
    parsed_medicines = models.JSONField(default=list, blank=True)
    pharmacist_notes = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_prescriptions")
    reviewed_at = models.DateTimeField(null=True, blank=True)
    expires_on = models.DateField(null=True, blank=True)


class PrescriptionImage(models.Model):
    prescription = models.OneToOneField(Prescription, on_delete=models.CASCADE)
    content = models.BinaryField()
    content_type = models.CharField(max_length=32)


class Cart(TimeStampedModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="cart")
    reminder_sent = models.BooleanField(default=False)
    last_activity_at = models.DateTimeField(auto_now=True)
    checkout_started_at = models.DateTimeField(null=True, blank=True)

    @property
    def subtotal(self):
        return sum(item.subtotal for item in self.items.select_related("product"))


class CartItem(TimeStampedModel):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="cart_items")
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])

    class Meta:
        constraints = [models.UniqueConstraint(fields=["cart", "product"], name="unique_cart_product")]

    @property
    def subtotal(self):
        return self.product.price * self.quantity


class Coupon(TimeStampedModel):
    code = models.CharField(max_length=40, unique=True)
    description = models.CharField(max_length=255)
    percentage_off = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    flat_off = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    min_order_value = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    max_discount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    starts_at = models.DateTimeField(default=timezone.now)
    ends_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def is_valid(self, total):
        return self.is_active and self.starts_at <= timezone.now() and (not self.ends_at or self.ends_at >= timezone.now()) and total >= self.min_order_value


class Order(TimeStampedModel):
    class PaymentMethod(models.TextChoices):
        RAZORPAY = "razorpay", "Razorpay"
        CASH_ON_DELIVERY = "cash_on_delivery", "Cash on delivery"

    class Status(models.TextChoices):
        PLACED = "placed", "Order Placed"
        PENDING_RX = "pending_rx", "Pending pharmacist approval"
        PROCESSING = "processing", "Processing"
        SHIPPED = "shipped", "Shipped"
        OUT_FOR_DELIVERY = "out_for_delivery", "Out for Delivery"
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"
        DELAYED = "delayed", "Delayed"
    order_number = models.CharField(max_length=24, unique=True, editable=False)
    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name="orders")
    shipping_address = models.JSONField(default=dict)
    prescription = models.ForeignKey(Prescription, on_delete=models.SET_NULL, null=True, blank=True, related_name="orders")
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.PLACED)
    status_note = models.TextField(blank=True)
    tracking_number = models.CharField(max_length=120, blank=True)
    tracking_url = models.URLField(blank=True)
    coupon = models.ForeignKey(Coupon, on_delete=models.SET_NULL, null=True, blank=True)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    shipping_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(max_length=20, choices=PaymentMethod.choices, default=PaymentMethod.RAZORPAY)
    payment_collected_at = models.DateTimeField(null=True, blank=True, editable=False)
    rx_approval_required = models.BooleanField(default=False)
    pharmacist_approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="approved_orders")
    pharmacist_approved_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def is_cash_on_delivery(self):
        return self.payment_method == self.PaymentMethod.CASH_ON_DELIVERY

    @property
    def has_confirmed_payment(self):
        if self.is_cash_on_delivery:
            return self.payment_collected_at is not None
        if self.pk is None:
            return False
        cached_payments = getattr(self, "_prefetched_objects_cache", {}).get("payments")
        if cached_payments is not None:
            return any(payment.status == PaymentTransaction.Status.SUCCESS for payment in cached_payments)
        return self.payments.filter(status=PaymentTransaction.Status.SUCCESS).exists()

    @property
    def payment_status(self):
        if self.has_confirmed_payment:
            return "paid"
        return "cancelled" if self.status == self.Status.CANCELLED else "pending"

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = f"HANE-{timezone.now():%y%m%d}-{uuid.uuid4().hex[:6].upper()}"
        super().save(*args, **kwargs)


class OrderItem(TimeStampedModel):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_items")
    product_name = models.CharField(max_length=220)
    sku = models.CharField(max_length=50)
    image_url = models.URLField(blank=True)
    active_salt = models.CharField(max_length=255, blank=True)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField()
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)


class PaymentTransaction(TimeStampedModel):
    class Status(models.TextChoices):
        CREATED = "created", "Created"
        SUCCESS = "success", "Success"
        FAILED = "failed", "Failed"
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="payments")
    razorpay_order_id = models.CharField(max_length=120, unique=True, null=True, blank=True)
    razorpay_payment_id = models.CharField(max_length=120, blank=True)
    razorpay_signature = models.CharField(max_length=255, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default="INR")
    method = models.CharField(max_length=40, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.CREATED)
    raw_response = models.JSONField(default=dict, blank=True)


class ContactMessage(TimeStampedModel):
    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    subject = models.CharField(max_length=180)
    message = models.TextField()
    is_resolved = models.BooleanField(default=False)
    admin_note = models.TextField(blank=True)


class NewsletterSubscriber(TimeStampedModel):
    email = models.EmailField(unique=True)
    is_active = models.BooleanField(default=True)
    unsubscribe_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    unsubscribed_at = models.DateTimeField(null=True, blank=True)


class ChatLog(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="chat_logs")
    session_id = models.CharField(max_length=80, blank=True)
    question = models.TextField()
    answer = models.TextField()
    intent = models.CharField(max_length=80, blank=True)


class DrugInteraction(TimeStampedModel):
    salt_a = models.ForeignKey(ActiveSalt, on_delete=models.CASCADE, related_name="interactions_from")
    salt_b = models.ForeignKey(ActiveSalt, on_delete=models.CASCADE, related_name="interactions_to")
    severity = models.CharField(max_length=20, choices=[("low", "Low"), ("moderate", "Moderate"), ("high", "High")], default="moderate")
    message = models.TextField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["salt_a", "salt_b"], name="unique_salt_interaction")]


class RefillReminder(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="refill_reminders")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    expected_refill_date = models.DateField()
    is_sent = models.BooleanField(default=False)
    last_order = models.ForeignKey(Order, on_delete=models.SET_NULL, null=True, blank=True)

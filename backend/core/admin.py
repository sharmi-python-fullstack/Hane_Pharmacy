"""
Django admin configuration for Hane Pharmacy.
Includes inline order management, prescription review, and status-triggered emails
directly from the Django admin interface.
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils import timezone
from django.utils.html import format_html

from .email_service import send_order_status_email
from .models import (
    ActiveSalt,
    Address,
    Cart,
    CartItem,
    Category,
    ChatLog,
    ContactMessage,
    Coupon,
    DrugInteraction,
    HeroBanner,
    MedicalBrand,
    NewsletterSubscriber,
    Order,
    OrderItem,
    OTPVerification,
    PaymentTransaction,
    Prescription,
    PrescriptionImage,
    Product,
    ProductImage,
    RefillReminder,
    SiteContentCMS,
    User,
)


# ---------------------------------------------------------------------------
# User
# ---------------------------------------------------------------------------

@admin.register(User)
class HaneUserAdmin(UserAdmin):
    ordering = ("email",)
    list_display = ("email", "first_name", "role", "is_email_verified", "is_active", "date_joined")
    list_filter = ("role", "is_email_verified", "is_active")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Profile", {"fields": ("first_name", "last_name", "phone", "role", "is_email_verified", "marketing_opt_in", "avatar")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "password1", "password2", "role")}),)
    search_fields = ("email", "first_name", "last_name")


# ---------------------------------------------------------------------------
# Product
# ---------------------------------------------------------------------------

class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ("image", "image_url", "alt_text", "sort_order")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "sku", "product_type", "price", "stock_quantity", "is_active", "is_demo", "is_featured")
    list_filter = ("product_type", "is_active", "is_demo", "is_featured", "category", "brand")
    list_editable = ("is_active", "is_demo", "is_featured", "stock_quantity")
    search_fields = ("name", "sku", "active_salts__name")
    prepopulated_fields = {"slug": ("name",)}
    filter_horizontal = ("active_salts",)
    inlines = [ProductImageInline]
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        ("Identity", {"fields": ("name", "slug", "sku", "brand", "category", "active_salts", "product_type")}),
        ("Packaging", {"fields": ("strength", "dosage_form", "pack_size")}),
        ("Content", {"fields": ("description", "usage_instructions", "warnings")}),
        ("Pricing & Stock", {"fields": ("price", "mrp", "tax_rate", "stock_quantity", "low_stock_threshold")}),
        ("Image", {"fields": ("image", "image_url", "source_url", "image_license")}),
        ("Flags", {"fields": ("is_active", "is_demo", "is_featured", "is_trending", "rating", "review_count")}),
        ("Timestamps", {"classes": ("collapse",), "fields": ("created_at", "updated_at")}),
    )


# ---------------------------------------------------------------------------
# Order — with inline items and direct status update with email trigger
# ---------------------------------------------------------------------------

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "product_name", "sku", "unit_price", "quantity", "subtotal")
    can_delete = False


class PaymentTransactionInline(admin.TabularInline):
    model = PaymentTransaction
    extra = 0
    readonly_fields = ("razorpay_order_id", "razorpay_payment_id", "amount", "status", "method", "created_at")
    fields = ("razorpay_order_id", "razorpay_payment_id", "amount", "status", "method", "created_at")
    can_delete = False


def _make_status_action(status_value, status_label):
    """Factory: create an admin action that sets order status and sends email."""
    def action(modeladmin, request, queryset):
        updated = 0
        for order in queryset.select_related("user").prefetch_related("items"):
            if order.status != status_value:
                order.status = status_value
                if status_value == Order.Status.DELIVERED and not order.delivered_at:
                    order.delivered_at = timezone.now()
                order.save(update_fields=["status", "delivered_at", "updated_at"])
                try:
                    send_order_status_email(order, status_value)
                except Exception:
                    pass
                updated += 1
        modeladmin.message_user(request, f"{updated} order(s) set to '{status_label}'. Status emails dispatched.")
    action.__name__ = f"mark_as_{status_value}"
    action.short_description = f"Mark selected as: {status_label}"
    return action


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_number", "user_email", "status_badge", "total_amount",
        "rx_approval_required", "pharmacist_approved_at", "created_at",
    )
    list_filter = ("status", "rx_approval_required")
    search_fields = ("order_number", "user__email")
    readonly_fields = (
        "order_number", "user", "subtotal", "discount_amount", "tax_amount",
        "shipping_amount", "total_amount", "rx_approval_required",
        "pharmacist_approved_by", "pharmacist_approved_at", "delivered_at",
        "created_at", "updated_at",
    )
    fieldsets = (
        ("Order", {"fields": ("order_number", "user", "shipping_address")}),
        ("Status", {"fields": ("status", "status_note", "tracking_number", "tracking_url")}),
        ("Prescription", {"fields": ("prescription", "rx_approval_required", "pharmacist_approved_by", "pharmacist_approved_at")}),
        ("Financials", {"fields": ("subtotal", "discount_amount", "tax_amount", "shipping_amount", "total_amount", "coupon")}),
        ("Timestamps", {"classes": ("collapse",), "fields": ("delivered_at", "created_at", "updated_at")}),
    )
    inlines = [OrderItemInline, PaymentTransactionInline]
    actions = [
        _make_status_action(Order.Status.PROCESSING, "Processing"),
        _make_status_action(Order.Status.SHIPPED, "Shipped"),
        _make_status_action(Order.Status.OUT_FOR_DELIVERY, "Out for delivery"),
        _make_status_action(Order.Status.DELIVERED, "Delivered"),
        _make_status_action(Order.Status.CANCELLED, "Cancelled"),
    ]

    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = "Customer"
    user_email.admin_order_field = "user__email"

    def status_badge(self, obj):
        colours = {
            "placed": "#087169", "processing": "#0369a1", "shipped": "#0369a1",
            "out_for_delivery": "#a16207", "delivered": "#15803d",
            "pending_rx": "#a16207", "cancelled": "#be123c", "delayed": "#a16207",
        }
        colour = colours.get(obj.status, "#334155")
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 8px;border-radius:99px;font-size:11px">{}</span>',
            colour,
            obj.get_status_display(),
        )
    status_badge.short_description = "Status"
    status_badge.allow_tags = True

    def save_model(self, request, obj, form, change):
        """Send status email when status changes via Django admin save."""
        if change:
            original = Order.objects.filter(pk=obj.pk).values("status").first()
            old_status = original["status"] if original else None
            super().save_model(request, obj, form, change)
            if old_status and old_status != obj.status:
                if obj.status == Order.Status.DELIVERED and not obj.delivered_at:
                    obj.delivered_at = timezone.now()
                    obj.save(update_fields=["delivered_at"])
                try:
                    send_order_status_email(obj, obj.status, obj.status_note)
                except Exception:
                    pass
        else:
            super().save_model(request, obj, form, change)


# ---------------------------------------------------------------------------
# Prescription with inline image preview
# ---------------------------------------------------------------------------

@admin.register(Prescription)
class PrescriptionAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "status_badge", "reviewed_by", "reviewed_at", "created_at")
    list_filter = ("status",)
    search_fields = ("user__email",)
    readonly_fields = ("user", "ocr_text", "parsed_medicines", "created_at", "updated_at", "image_preview")
    fields = (
        "user", "status", "image_preview", "ocr_text", "parsed_medicines",
        "pharmacist_notes", "reviewed_by", "reviewed_at", "expires_on",
        "created_at", "updated_at"
    )
    actions = ["approve_prescriptions", "reject_prescriptions"]
    
    def status_badge(self, obj):
        colours = {
            "pending": "#a16207", "processing": "#0369a1",
            "approved": "#15803d", "rejected": "#be123c",
        }
        colour = colours.get(obj.status, "#334155")
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 8px;border-radius:99px;font-size:11px">{}</span>',
            colour,
            obj.get_status_display(),
        )
    status_badge.short_description = "Status"
    status_badge.allow_tags = True
    
    def image_preview(self, obj):
        if obj.pk:
            return format_html(
                '<a href="/api/prescriptions/{}/image/" target="_blank" style="color:#0369a1">View prescription image</a>',
                obj.pk
            )
        return "No image"
    image_preview.short_description = "Prescription Image"
    
    def approve_prescriptions(self, request, queryset):
        from .email_service import send_prescription_review_email, send_order_payment_ready_email
        from django.db import transaction
        
        updated = 0
        total_orders = 0
        for prescription in queryset.filter(status__in=["pending", "processing"]):
            with transaction.atomic():
                prescription.status = Prescription.Status.APPROVED
                prescription.reviewed_by = request.user
                prescription.reviewed_at = timezone.now()
                prescription.pharmacist_notes = "Approved by admin panel."
                prescription.save()
                
                # Find linked orders and approve them too
                linked_orders = list(
                    Order.objects.select_for_update().filter(
                        prescription=prescription,
                        rx_approval_required=True,
                        pharmacist_approved_at__isnull=True
                    ).exclude(status__in=[Order.Status.CANCELLED, Order.Status.DELIVERED])
                )
                order_numbers = [o.order_number for o in linked_orders]
                
                # Approve each order for payment
                for order in linked_orders:
                    order.pharmacist_approved_by = request.user
                    order.pharmacist_approved_at = timezone.now()
                    order.status = Order.Status.PLACED
                    order.status_note = "Prescription and order items approved for payment."
                    order.save(update_fields=["pharmacist_approved_by", "pharmacist_approved_at", "status", "status_note", "updated_at"])
                    
                    # Send payment ready email for each order
                    try:
                        send_order_payment_ready_email(order)
                    except Exception:
                        pass
                
                # Also send the prescription review email
                try:
                    send_prescription_review_email(prescription, True, order_numbers)
                except Exception:
                    pass
                
                updated += 1
                total_orders += len(linked_orders)
        
        self.message_user(request, f"{updated} prescription(s) approved. {total_orders} order(s) released for payment. Emails sent.")
    approve_prescriptions.short_description = "Approve selected prescriptions & release orders for payment"
    
    def reject_prescriptions(self, request, queryset):
        from .email_service import send_prescription_review_email
        from django.db import transaction
        
        updated = 0
        for prescription in queryset.filter(status__in=["pending", "processing"]):
            prescription.status = Prescription.Status.REJECTED
            prescription.reviewed_by = request.user
            prescription.reviewed_at = timezone.now()
            prescription.pharmacist_notes = "Rejected — please upload a clearer prescription."
            prescription.save()
            
            # Find and cancel linked orders
            linked_orders = list(prescription.orders.filter(status=Order.Status.PENDING_RX))
            order_numbers = [o.order_number for o in linked_orders]
            
            for order in linked_orders:
                # Restore stock
                for item in order.items.all():
                    from django.db.models import F
                    Product.objects.filter(pk=item.product_id).update(
                        stock_quantity=F("stock_quantity") + item.quantity
                    )
                order.status = Order.Status.CANCELLED
                order.status_note = f"Prescription rejected: {prescription.pharmacist_notes}"
                order.save()
            
            try:
                send_prescription_review_email(prescription, False, order_numbers)
            except Exception:
                pass
            
            updated += 1
        
        self.message_user(request, f"{updated} prescription(s) rejected. Orders cancelled, stock restored, emails sent.")
    reject_prescriptions.short_description = "Reject selected prescriptions"
    
    def has_add_permission(self, request):
        # Prescriptions should only be uploaded via the app, not Django admin
        return False
    
    def save_model(self, request, obj, form, change):
        """Auto-set reviewed_by and reviewed_at when status changes to approved/rejected."""
        if change:
            original = Prescription.objects.filter(pk=obj.pk).values("status").first()
            old_status = original["status"] if original else None
            
            # If status changed to approved or rejected, set review fields
            if old_status and old_status != obj.status and obj.status in [Prescription.Status.APPROVED, Prescription.Status.REJECTED]:
                if not obj.reviewed_by:
                    obj.reviewed_by = request.user
                if not obj.reviewed_at:
                    obj.reviewed_at = timezone.now()
        
        super().save_model(request, obj, form, change)


# ---------------------------------------------------------------------------
# CMS
# ---------------------------------------------------------------------------

@admin.register(SiteContentCMS)
class SiteContentCMSAdmin(admin.ModelAdmin):
    list_display = ("key", "page", "title", "is_published", "updated_at")
    list_filter = ("page", "is_published")
    search_fields = ("key", "title")
    list_editable = ("is_published",)


# ---------------------------------------------------------------------------
# Hero Banner
# ---------------------------------------------------------------------------

@admin.register(HeroBanner)
class HeroBannerAdmin(admin.ModelAdmin):
    list_display = ("title", "is_active", "sort_order", "cta_label", "cta_url")
    list_editable = ("is_active", "sort_order")


# ---------------------------------------------------------------------------
# Coupon
# ---------------------------------------------------------------------------

@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ("code", "description", "percentage_off", "flat_off", "is_active", "ends_at")
    list_filter = ("is_active",)
    list_editable = ("is_active",)


# ---------------------------------------------------------------------------
# Newsletter subscriber with unsubscribe tracking
# ---------------------------------------------------------------------------

@admin.register(NewsletterSubscriber)
class NewsletterSubscriberAdmin(admin.ModelAdmin):
    list_display = ("email", "is_active", "created_at", "unsubscribed_at")
    list_filter = ("is_active",)
    search_fields = ("email",)
    readonly_fields = ("unsubscribe_token", "unsubscribed_at")


# ---------------------------------------------------------------------------
# Category & Brand
# ---------------------------------------------------------------------------

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active", "sort_order")
    list_editable = ("is_active", "sort_order")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(MedicalBrand)
class MedicalBrandAdmin(admin.ModelAdmin):
    list_display = ("name", "is_featured", "sort_order", "offer_text")
    list_editable = ("is_featured", "sort_order")
    prepopulated_fields = {"slug": ("name",)}


# ---------------------------------------------------------------------------
# Contact messages
# ---------------------------------------------------------------------------

@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "subject", "is_resolved", "created_at")
    list_filter = ("is_resolved",)
    list_editable = ("is_resolved",)
    search_fields = ("email", "name", "subject")


# ---------------------------------------------------------------------------
# Remaining models with simple registration
# ---------------------------------------------------------------------------

for model in [
    OTPVerification, ActiveSalt, ProductImage, Address,
    PrescriptionImage, Cart, CartItem, OrderItem, PaymentTransaction,
    ChatLog, DrugInteraction, RefillReminder,
]:
    admin.site.register(model)

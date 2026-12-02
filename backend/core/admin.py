from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import *


@admin.register(User)
class HaneUserAdmin(UserAdmin):
    ordering = ("email",)
    list_display = ("email", "first_name", "role", "is_email_verified", "is_active")
    fieldsets = ((None, {"fields": ("email", "password")}), ("Profile", {"fields": ("first_name", "last_name", "phone", "role", "is_email_verified", "marketing_opt_in", "avatar")}), ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}), ("Dates", {"fields": ("last_login", "date_joined")}))
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "password1", "password2", "role")} ),)
    search_fields = ("email", "first_name", "last_name")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "sku", "product_type", "price", "stock_quantity", "is_active")
    list_filter = ("product_type", "is_active", "category", "brand")
    search_fields = ("name", "sku", "active_salts__name")
    prepopulated_fields = {"slug": ("name",)}
    filter_horizontal = ("active_salts",)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "user", "status", "total_amount", "created_at")
    list_filter = ("status", "rx_approval_required")
    search_fields = ("order_number", "user__email")


for model in [OTPVerification, SiteContentCMS, HeroBanner, MedicalBrand, Category, ActiveSalt, ProductImage, Address, Prescription, Cart, CartItem, Coupon, OrderItem, PaymentTransaction, ContactMessage, NewsletterSubscriber, ChatLog, DrugInteraction, RefillReminder]:
    admin.site.register(model)

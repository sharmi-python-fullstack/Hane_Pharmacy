from django.http import JsonResponse
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView

from .views import (AddressViewSet, BannerViewSet, BrandViewSet, CMSViewSet, CartItemDetailView, CartSafetyView,
                    CartView, CategoryViewSet, ActiveSaltViewSet, ChatbotView, ConfigView, ContactViewSet, CouponViewSet, DashboardView,
                    ForgotPasswordView, MeView, NewsletterSubscribeView, NewsletterUnsubscribeView, OrderViewSet,
                    PrescriptionViewSet, ProductImageViewSet, ProductViewSet, RazorpayCreateOrderView, RazorpayVerifyView, ResetPasswordView,
                    SendRegisterOTPView, SymptomSearchView, VerifyRegisterOTPView)
from .views import ChatLogViewSet, NewsletterManagementViewSet, OrderTrackingView, PaymentViewSet, UserManagementViewSet

router = DefaultRouter()
router.register("products", ProductViewSet, basename="product")
router.register("categories", CategoryViewSet, basename="category")
router.register("salts", ActiveSaltViewSet, basename="salt")
router.register("brands", BrandViewSet, basename="brand")
router.register("banners", BannerViewSet, basename="banner")
router.register("product-images", ProductImageViewSet, basename="product-image")
router.register("content", CMSViewSet, basename="content")
router.register("addresses", AddressViewSet, basename="address")
router.register("prescriptions", PrescriptionViewSet, basename="prescription")
router.register("orders", OrderViewSet, basename="order")
router.register("contact", ContactViewSet, basename="contact")
router.register("coupons", CouponViewSet, basename="coupon")
router.register("users", UserManagementViewSet, basename="user")
router.register("newsletter-subscribers", NewsletterManagementViewSet, basename="newsletter-subscriber")
router.register("payments", PaymentViewSet, basename="payment")
router.register("chat-logs", ChatLogViewSet, basename="chat-log")

urlpatterns = [
    path("health/", lambda request: JsonResponse({"status": "ok", "service": "hane-pharmacy-api"})),
    path("auth/login/", TokenObtainPairView.as_view()),
    path("auth/send-register-otp/", SendRegisterOTPView.as_view()), path("auth/verify-register-otp/", VerifyRegisterOTPView.as_view()),
    path("auth/forgot-password/", ForgotPasswordView.as_view()), path("auth/reset-password/", ResetPasswordView.as_view()), path("auth/me/", MeView.as_view()),
    path("cart/", CartView.as_view()), path("cart/items/<int:pk>/", CartItemDetailView.as_view()), path("cart/safety/", CartSafetyView.as_view()),
    path("payments/create-order/", RazorpayCreateOrderView.as_view()), path("payments/verify/", RazorpayVerifyView.as_view()),
    path("newsletter/subscribe/", NewsletterSubscribeView.as_view()), path("newsletter/unsubscribe/<uuid:token>/", NewsletterUnsubscribeView.as_view()),
    path("symptom-search/", SymptomSearchView.as_view()), path("chatbot/", ChatbotView.as_view()), path("dashboard/", DashboardView.as_view()), path("config/", ConfigView.as_view()),
    path("track-order/", OrderTrackingView.as_view()),
    path("", include(router.urls)),
]

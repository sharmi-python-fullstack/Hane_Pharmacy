import logging
from decimal import Decimal, ROUND_HALF_UP
from mimetypes import guess_type

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.db.models import F, Q, Sum
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.throttling import AnonRateThrottle
from rest_framework_simplejwt.tokens import RefreshToken

from .ai_services import (cart_safety_check, chatbot_reply, parse_prescription, simple_demand_forecast,
                          substitute_recommendations, symptom_search)
from .email_service import (send_abandoned_cart_email, send_newsletter_welcome_email,
                            send_newsletter_unsubscribe_email,
                            send_order_confirmation_email, send_password_reset_otp_email,
                            send_prescription_review_email, send_registration_otp_email,
                            send_welcome_email)
from .models import (ActiveSalt, Address, Cart, CartItem, Category, ChatLog, ContactMessage, Coupon, HeroBanner,
                     MedicalBrand, NewsletterSubscriber, Order, OrderItem, OTPVerification, PaymentTransaction,
                     Prescription, PrescriptionImage, Product, ProductImage, SiteContentCMS, User, razorpay_test_ready)
from .order_workflow import update_order
from .permissions import IsAdminRole, IsPharmacistOrAdmin
from .serializers import (ActiveSaltSerializer, AddressSerializer, CartItemSerializer, CartSerializer, CategorySerializer,
                          ChatLogSerializer, ContactMessageSerializer, CouponSerializer, HeroBannerSerializer,
                          MedicalBrandSerializer, NewsletterAdminSerializer, NewsletterSerializer, OrderSerializer, OrderUpdateSerializer, PasswordResetSerializer,
                          PaymentTransactionSerializer, PrescriptionSerializer, ProductDetailSerializer, ProductImageSerializer,
                          ProductListSerializer, SiteContentSerializer, UserAdminSerializer, UserSerializer)

logger = logging.getLogger(__name__)


class OTPThrottle(AnonRateThrottle):
    rate = "10/hour"


def _tokens_for(user):
    refresh = RefreshToken.for_user(user)
    return {"access": str(refresh.access_token), "refresh": str(refresh)}


class SendRegisterOTPView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [OTPThrottle]

    def post(self, request):
        email = request.data.get("email", "").strip().lower()
        password = request.data.get("password", "")
        if not email or not password:
            return Response({"detail": "Email and password are required."}, status=400)
        try:
            validate_email(email)
            validate_password(password, User(email=email))
        except ValidationError as exc:
            return Response({"detail": " ".join(exc.messages)}, status=400)
        if User.objects.filter(email__iexact=email).exists():
            return Response({"detail": "An account with this email already exists."}, status=400)
        otp = OTPVerification.issue(email, OTPVerification.Purpose.REGISTER, {
            "first_name": request.data.get("first_name", "")[:150], "last_name": request.data.get("last_name", "")[:150],
            "phone": request.data.get("phone", "")[:20], "password_hash": make_password(password),
            "marketing_opt_in": bool(request.data.get("marketing_opt_in", False)),
        })
        if not send_registration_otp_email(email, otp.code):
            otp.delete()
            return Response({"detail": "Could not send the verification email. Please try again later."}, status=503)
        return Response({"detail": "Verification code sent. It expires in 10 minutes.", "expires_in": 600}, status=201)


class VerifyRegisterOTPView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [OTPThrottle]

    @transaction.atomic
    def post(self, request):
        email = request.data.get("email", "").strip().lower()
        code = str(request.data.get("code", ""))
        otp = OTPVerification.objects.select_for_update().filter(email=email, purpose=OTPVerification.Purpose.REGISTER, consumed_at__isnull=True).order_by("-created_at").first()
        if not otp:
            return Response({"detail": "Request a new verification code."}, status=400)
        valid = otp.is_valid(code)
        otp.attempts += 1
        otp.save(update_fields=["attempts", "updated_at"])
        if not valid:
            return Response({"detail": "That code is invalid or expired."}, status=400)
        data = otp.pending_data
        user = User.objects.create(email=email, first_name=data.get("first_name", ""), last_name=data.get("last_name", ""), phone=data.get("phone", ""), password=data["password_hash"], marketing_opt_in=data.get("marketing_opt_in", False), is_email_verified=True)
        otp.consumed_at = timezone.now()
        otp.save(update_fields=["consumed_at", "updated_at"])
        Cart.objects.get_or_create(user=user)
        send_welcome_email(user)
        return Response({"user": UserSerializer(user).data, "tokens": _tokens_for(user)}, status=201)


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [OTPThrottle]

    def post(self, request):
        email = request.data.get("email", "").strip().lower()
        # Neutral response prevents email enumeration.
        user_exists = User.objects.filter(email__iexact=email).exists()
        if user_exists:
            otp = OTPVerification.issue(email, OTPVerification.Purpose.PASSWORD_RESET)
            send_password_reset_otp_email(email, otp.code)
        return Response({"detail": "If that email belongs to an account, a code has been sent.", "expires_in": 600})


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [OTPThrottle]

    @transaction.atomic
    def post(self, request):
        serializer = PasswordResetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].lower()
        otp = OTPVerification.objects.select_for_update().filter(email=email, purpose=OTPVerification.Purpose.PASSWORD_RESET, consumed_at__isnull=True).order_by("-created_at").first()
        if not otp:
            return Response({"detail": "Request a new code."}, status=400)
        valid = otp.is_valid(serializer.validated_data["code"])
        otp.attempts += 1
        otp.save(update_fields=["attempts", "updated_at"])
        if not valid:
            return Response({"detail": "That code is invalid or expired."}, status=400)
        user = get_object_or_404(User, email=email)
        user.set_password(serializer.validated_data["password"])
        user.save(update_fields=["password"])
        otp.consumed_at = timezone.now()
        otp.save(update_fields=["consumed_at", "updated_at"])
        return Response({"detail": "Password updated. You can now sign in."})


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.select_related("brand", "category").prefetch_related("active_salts", "images").all()
    lookup_field = "slug"

    def get_serializer_class(self):
        return ProductDetailSerializer if self.action == "retrieve" else ProductListSerializer

    def get_permissions(self):
        return [IsAdminRole()] if self.action in {"create", "update", "partial_update", "destroy"} else [AllowAny()]

    def get_queryset(self):
        qs = super().get_queryset()
        if not (self.request.user.is_authenticated and self.request.user.is_staff_member):
            qs = qs.filter(is_active=True, is_demo=False)
            if not razorpay_test_ready():
                qs = qs.exclude(sku=Product.TEST_RX_SKU)
        params = self.request.query_params
        search = params.get("search") or params.get("q")
        if search:
            qs = qs.filter(Q(name__icontains=search) | Q(description__icontains=search) | Q(brand__name__icontains=search) | Q(category__name__icontains=search) | Q(active_salts__name__icontains=search)).distinct()
        for flag in ("is_featured", "is_trending"):
            if params.get(flag) == "true":
                qs = qs.filter(**{flag: True})
        for param, field in [("category", "category__slug"), ("brand", "brand__slug"), ("type", "product_type")]:
            if params.get(param): qs = qs.filter(**{field: params[param]})
        if params.get("salt"):
            qs = qs.filter(active_salts__slug=params["salt"])
        if params.get("min_price"):
            qs = qs.filter(price__gte=params["min_price"])
        if params.get("max_price"):
            qs = qs.filter(price__lte=params["max_price"])
        order = params.get("ordering")
        if order in {"price", "-price", "name", "-created_at", "-rating"}:
            qs = qs.order_by(order)
        return qs

    @action(detail=True, methods=["get"])
    def substitutes(self, request, slug=None):
        return Response(ProductListSerializer(substitute_recommendations(self.get_object()), many=True).data)


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    lookup_field = "slug"

    def get_permissions(self):
        return [IsAdminRole()] if self.action in {"create", "update", "partial_update", "destroy"} else [AllowAny()]


class ActiveSaltViewSet(viewsets.ModelViewSet):
    queryset = ActiveSalt.objects.all().order_by("name")
    serializer_class = ActiveSaltSerializer
    lookup_field = "slug"

    def get_permissions(self):
        return [IsAdminRole()] if self.action in {"create", "update", "partial_update", "destroy"} else [AllowAny()]


class BrandViewSet(viewsets.ModelViewSet):
    queryset = MedicalBrand.objects.all()
    serializer_class = MedicalBrandSerializer
    lookup_field = "slug"

    def get_permissions(self):
        return [IsAdminRole()] if self.action in {"create", "update", "partial_update", "destroy"} else [AllowAny()]


class BannerViewSet(viewsets.ModelViewSet):
    queryset = HeroBanner.objects.all()
    serializer_class = HeroBannerSerializer

    def get_queryset(self):
        return HeroBanner.objects.all() if self.request.user.is_authenticated and self.request.user.is_staff_member else HeroBanner.objects.filter(is_active=True)

    def get_permissions(self):
        return [IsAdminRole()] if self.action in {"create", "update", "partial_update", "destroy"} else [AllowAny()]


class ProductImageViewSet(viewsets.ModelViewSet):
    queryset = ProductImage.objects.select_related("product").order_by("product_id", "sort_order")
    serializer_class = ProductImageSerializer
    permission_classes = [IsAdminRole]


class CMSViewSet(viewsets.ModelViewSet):
    queryset = SiteContentCMS.objects.all()
    serializer_class = SiteContentSerializer
    lookup_field = "key"

    def get_queryset(self):
        qs = SiteContentCMS.objects.all()
        if not (self.request.user.is_authenticated and self.request.user.is_staff_member): qs = qs.filter(is_published=True)
        if self.request.query_params.get("page"): qs = qs.filter(page=self.request.query_params["page"])
        return qs

    def get_permissions(self):
        return [IsAdminRole()] if self.action in {"create", "update", "partial_update", "destroy"} else [AllowAny()]


class AddressViewSet(viewsets.ModelViewSet):
    serializer_class = AddressSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self): return Address.objects.filter(user=self.request.user)
    def perform_create(self, serializer): serializer.save(user=self.request.user)


class CartView(APIView):
    permission_classes = [IsAuthenticated]

    def _cart(self, user):
        return Cart.objects.prefetch_related("items__product__active_salts", "items__product__images").get_or_create(user=user)[0]

    def get(self, request):
        cart = self._cart(request.user)
        return Response({"cart": CartSerializer(cart).data, "safety": cart_safety_check([item.product for item in cart.items.all()])})

    def post(self, request):
        cart = self._cart(request.user)
        serializer = CartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = serializer.validated_data["product"]
        quantity = serializer.validated_data["quantity"]
        if not product.can_purchase:
            return Response({"detail": "This demo catalog listing cannot be purchased until its details, price, tax, and stock are verified."}, status=400)
        if product.stock_quantity < quantity:
            return Response({"detail": "That quantity is not available."}, status=400)
        item, created = CartItem.objects.get_or_create(cart=cart, product=product, defaults={"quantity": quantity})
        if not created:
            item.quantity += quantity
            if item.quantity > product.stock_quantity: return Response({"detail": "That quantity is not available."}, status=400)
            item.save()
        cart.reminder_sent = False
        cart.save()
        return Response(CartSerializer(self._cart(request.user)).data, status=201)


class CartItemDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _item(self, request, pk): return get_object_or_404(CartItem, pk=pk, cart__user=request.user)
    def patch(self, request, pk):
        item = self._item(request, pk); qty = int(request.data.get("quantity", item.quantity))
        if not item.product.can_purchase: return Response({"detail": "This product is unavailable for checkout."}, status=400)
        if qty < 1 or qty > item.product.stock_quantity: return Response({"detail": "Invalid quantity."}, status=400)
        item.quantity = qty; item.save(); item.cart.reminder_sent = False; item.cart.save(); return Response(CartItemSerializer(item).data)
    def delete(self, request, pk):
        item = self._item(request, pk); cart = item.cart; item.delete(); cart.reminder_sent = False; cart.save(); return Response(status=204)


class CartSafetyView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return Response(cart_safety_check([item.product for item in cart.items.select_related("product").prefetch_related("product__active_salts")]))


class PrescriptionViewSet(viewsets.ModelViewSet):
    serializer_class = PrescriptionSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        qs = Prescription.objects.select_related("user", "reviewed_by").order_by("-created_at", "-pk")
        return qs if self.request.user.is_staff_member else qs.filter(user=self.request.user)

    def perform_create(self, serializer):
        upload = serializer.validated_data["image"]
        upload.seek(0)
        image_bytes = upload.read()
        content_type = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}[upload.image.format]
        try:
            with transaction.atomic():
                prescription = serializer.save(user=self.request.user, image="", status=Prescription.Status.PENDING)
                PrescriptionImage.objects.create(prescription=prescription, content=image_bytes, content_type=content_type)
        except Exception:
            logger.exception("Prescription file storage failed for user_id=%s", self.request.user.pk)
            raise

        try:
            output = parse_prescription(image_bytes)
            prescription.ocr_text = output["ocr_text"]
            prescription.parsed_medicines = output["matches"]
            prescription.save(update_fields=["ocr_text", "parsed_medicines", "updated_at"])
        except Exception:
            logger.exception("Prescription post-upload processing failed for user_id=%s", self.request.user.pk)

    @action(detail=True, methods=["get"], url_path="image")
    def download_image(self, request, pk=None):
        prescription = self.get_object()
        stored = PrescriptionImage.objects.filter(prescription=prescription).first()
        if stored:
            response = HttpResponse(bytes(stored.content), content_type=stored.content_type)
        elif prescription.image:
            content_type = guess_type(prescription.image.name)[0]
            if content_type not in {"image/jpeg", "image/png", "image/webp"}:
                return Response({"detail": "Prescription preview unavailable."}, status=404)
            try:
                response = FileResponse(prescription.image.open("rb"), content_type=content_type)
            except OSError:
                return Response({"detail": "Prescription preview unavailable. Upload the image again."}, status=404)
        else:
            return Response({"detail": "Prescription preview unavailable."}, status=404)
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        return response

    @action(detail=True, methods=["post"], permission_classes=[IsPharmacistOrAdmin])
    @transaction.atomic
    def review(self, request, pk=None):
        prescription = get_object_or_404(Prescription.objects.select_for_update(), pk=pk)
        decision = request.data.get("status")
        if decision not in {Prescription.Status.APPROVED, Prescription.Status.REJECTED}: return Response({"detail": "Use approved or rejected."}, status=400)
        pharmacist_notes = request.data.get("pharmacist_notes", "")
        if not isinstance(pharmacist_notes, str):
            return Response({"pharmacist_notes": "Enter review notes as text."}, status=400)
        prescription.status = decision; prescription.pharmacist_notes = pharmacist_notes; prescription.reviewed_by = request.user; prescription.reviewed_at = timezone.now(); prescription.save()
        pending_orders = list(
            Order.objects.select_for_update()
            .filter(prescription=prescription, status=Order.Status.PENDING_RX, rx_approval_required=True)
            .prefetch_related("items")
        )
        order_numbers = [order.order_number for order in pending_orders]
        if decision == Prescription.Status.REJECTED:
            note = prescription.pharmacist_notes.strip() or "The prescription did not meet review requirements."
            for order in pending_orders:
                for item in order.items.all():
                    Product.objects.filter(pk=item.product_id).update(
                        stock_quantity=F("stock_quantity") + item.quantity
                    )
                order.status = Order.Status.CANCELLED
                order.status_note = f"Prescription rejected: {note}"
                order.save(update_fields=["status", "status_note", "updated_at"])
        transaction.on_commit(
            lambda: send_prescription_review_email(
                prescription,
                decision == Prescription.Status.APPROVED,
                order_numbers,
            )
        )
        return Response(self.get_serializer(prescription).data)


class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "patch", "head", "options"]
    queryset = Order.objects.select_related("user", "prescription").prefetch_related("items", "payments")

    def get_queryset(self):
        if not self.request.user.is_staff_member:
            return self.queryset.filter(user=self.request.user)
        if self.request.query_params.get("awaiting_rx") == "true":
            return self.queryset.filter(
                prescription__isnull=False,
                rx_approval_required=True,
                pharmacist_approved_at__isnull=True,
                status__in=[Order.Status.PENDING_RX, Order.Status.PLACED],
            )
        return self.queryset

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        payment_method = request.data.get("payment_method", Order.PaymentMethod.RAZORPAY)
        if payment_method not in Order.PaymentMethod.values:
            return Response({"payment_method": "Choose Razorpay or Cash on delivery."}, status=400)
        cart = Cart.objects.select_for_update().prefetch_related("items__product__active_salts").filter(user=request.user).first()
        if not cart or not cart.items.exists(): return Response({"detail": "Your cart is empty."}, status=400)
        items = list(cart.items.all())
        test_items = [item for item in items if item.product.is_test_product]
        if test_items and (len(items) != 1 or not razorpay_test_ready()):
            return Response({"detail": "Check out the test prescription item on its own with Razorpay Test Mode enabled."}, status=400)
        locked_products = {product.id: product for product in Product.objects.select_for_update().filter(id__in=[item.product_id for item in items]).order_by("id")}
        for item in items:
            item.product = locked_products[item.product_id]
            if not item.product.can_purchase:
                return Response({"detail": f"{item.product.name} is a demo catalog listing and cannot be purchased until it has been verified."}, status=400)
            if not item.product.is_active or item.quantity > item.product.stock_quantity: return Response({"detail": f"{item.product.name} no longer has enough stock."}, status=400)
        address = request.data.get("shipping_address")
        if request.data.get("address_id"):
            address = AddressSerializer(get_object_or_404(Address, id=request.data["address_id"], user=request.user)).data
        if not isinstance(address, dict) or any(not str(address.get(key, "")).strip() for key in ("full_name", "phone", "line1", "city", "state", "postal_code")):
            return Response({"detail": "A complete shipping address is required."}, status=400)
        rx_items = [item for item in items if item.product.product_type == Product.ProductType.RX]
        prescription = None
        if request.data.get("prescription_id"):
            prescription = get_object_or_404(Prescription, id=request.data["prescription_id"], user=request.user)
        if rx_items and not prescription:
            return Response({"detail": "A prescription is required for prescription-only medicines."}, status=400)
        if prescription and (prescription.status == Prescription.Status.REJECTED or (prescription.expires_on and prescription.expires_on < timezone.localdate())):
            return Response({"detail": "Please upload a valid, current prescription."}, status=400)
        subtotal = sum((item.product.price * item.quantity for item in items), Decimal("0.00"))
        coupon = None; discount = Decimal("0.00")
        if request.data.get("coupon_code"):
            coupon = Coupon.objects.filter(code__iexact=request.data["coupon_code"]).first()
            if not coupon or not coupon.is_valid(subtotal): return Response({"detail": "That coupon is not valid for this cart."}, status=400)
            discount = coupon.flat_off or min(subtotal * coupon.percentage_off / 100, coupon.max_discount or subtotal)
        taxable = max(Decimal("0"), subtotal - discount)
        tax = sum((item.product.price * item.quantity * item.product.tax_rate / 100 for item in items), Decimal("0.00")).quantize(Decimal(".01"), rounding=ROUND_HALF_UP)
        shipping = Decimal("0") if taxable >= 499 else Decimal("49")
        # Every Rx order requires a pharmacist to verify its actual items, even if an uploaded image was previously approved.
        status_value = Order.Status.PENDING_RX if rx_items else Order.Status.PLACED
        order = Order.objects.create(
            user=request.user,
            shipping_address=address,
            prescription=prescription,
            status=status_value,
            coupon=coupon,
            subtotal=subtotal,
            discount_amount=discount,
            tax_amount=tax,
            shipping_amount=shipping,
            total_amount=taxable + tax + shipping,
            rx_approval_required=bool(rx_items),
            payment_method=payment_method,
        )
        for item in items:
            product = item.product
            OrderItem.objects.create(order=order, product=product, product_name=product.name, sku=product.sku, image_url=product.image_url, active_salt=", ".join(product.active_salts.values_list("name", flat=True)), unit_price=product.price, quantity=item.quantity, subtotal=product.price * item.quantity)
            product.stock_quantity -= item.quantity; product.save(update_fields=["stock_quantity", "updated_at"])
        cart.items.all().delete(); cart.reminder_sent = True; cart.checkout_started_at = timezone.now(); cart.save()
        transaction.on_commit(lambda: send_order_confirmation_email(order))
        return Response(OrderSerializer(order).data, status=201)

    def partial_update(self, request, *args, **kwargs):
        if not request.user.is_staff_member:
            return Response({"detail": "Only staff can update orders."}, status=403)
        order = self.get_object()
        serializer = OrderUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        changes = dict(serializer.validated_data)
        confirmed_cash = changes.pop("confirm_cash_collected", False)
        try:
            order = update_order(order.pk, changes, confirm_cash_collected=confirmed_cash)
        except ValidationError as error:
            return Response({"detail": error.messages[0]}, status=400)
        return Response(OrderSerializer(order).data)

    @action(detail=True, methods=["post"], permission_classes=[IsPharmacistOrAdmin])
    @transaction.atomic
    def approve_prescription(self, request, pk=None):
        prescription_id = self.get_object().prescription_id
        if not prescription_id:
            return Response({"detail": "This order does not have a prescription to review."}, status=400)

        prescription = get_object_or_404(Prescription.objects.select_for_update(), pk=prescription_id)
        order = get_object_or_404(Order.objects.select_for_update(), pk=pk, prescription=prescription)
        if not order.rx_approval_required or order.status not in {Order.Status.PENDING_RX, Order.Status.PLACED}:
            return Response({"detail": "This order is not awaiting prescription approval."}, status=400)
        if order.pharmacist_approved_at:
            return Response(OrderSerializer(order).data)
        if prescription.user_id != order.user_id or prescription.status == Prescription.Status.REJECTED or (prescription.expires_on and prescription.expires_on < timezone.localdate()):
            return Response({"detail": "A valid, current prescription is required."}, status=400)
        if prescription.status != Prescription.Status.APPROVED:
            if request.data.get("approve_image") is not True:
                return Response({"detail": "Review and approve the uploaded image for this order first."}, status=400)
            prescription.status = Prescription.Status.APPROVED
            prescription.reviewed_by = request.user
            prescription.reviewed_at = timezone.now()
            prescription.save(update_fields=["status", "reviewed_by", "reviewed_at", "updated_at"])

        order.pharmacist_approved_by = request.user
        order.pharmacist_approved_at = timezone.now()
        order.status = Order.Status.PLACED
        order.status_note = (
            "Prescription and order items approved for dispatch. Cash is due on delivery."
            if order.is_cash_on_delivery else "Prescription and order items approved for payment."
        )
        order.save(update_fields=["pharmacist_approved_by", "pharmacist_approved_at", "status", "status_note", "updated_at"])
        return Response(OrderSerializer(order).data)


class RazorpayCreateOrderView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        order = get_object_or_404(Order.objects.select_for_update(), order_number=request.data.get("order_number"), user=request.user)
        if order.is_cash_on_delivery:
            return Response({"detail": "This order is payable by cash on delivery."}, status=400)
        if order.items.filter(sku=Product.TEST_RX_SKU).exists() and not razorpay_test_ready():
            return Response({"detail": "This order can only be paid in Razorpay Test Mode."}, status=503)
        if order.status in {Order.Status.CANCELLED, Order.Status.DELIVERED} or (order.rx_approval_required and not order.pharmacist_approved_at): return Response({"detail": "This order is not eligible for payment or awaits pharmacist approval."}, status=400)
        if order.payments.filter(status=PaymentTransaction.Status.SUCCESS).exists(): return Response({"detail": "This order has already been paid."}, status=400)
        if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET: return Response({"detail": "Razorpay keys are not configured."}, status=503)
        key_id = settings.RAZORPAY_KEY_ID
        amount = int(order.total_amount * 100)
        payment = order.payments.filter(status=PaymentTransaction.Status.CREATED, raw_response__hane_key_id=key_id).first()
        try:
            if not payment:
                import razorpay
                client = razorpay.Client(auth=(key_id, settings.RAZORPAY_KEY_SECRET))
                remote = client.order.create({"amount": amount, "currency": "INR", "receipt": order.order_number})
                payment = PaymentTransaction.objects.create(
                    order=order, razorpay_order_id=remote["id"], amount=order.total_amount,
                    raw_response={**remote, "hane_key_id": key_id},
                )
        except Exception:
            logger.exception("Razorpay create order failed")
            return Response({"detail": "Unable to start Razorpay checkout. Try again shortly."}, status=502)
        return Response({"key": key_id, "razorpay_order_id": payment.razorpay_order_id, "amount": amount, "currency": "INR", "name": "Hane Pharmacy", "description": f"Order {order.order_number}", "payment_id": payment.id})


class RazorpayVerifyView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        callback = {field: request.data.get(field) for field in ("razorpay_order_id", "razorpay_payment_id", "razorpay_signature")}
        if not all(isinstance(value, str) and 0 < len(value) <= 120 for value in callback.values()):
            return Response({"detail": "The Razorpay confirmation is incomplete."}, status=400)
        payment = get_object_or_404(PaymentTransaction, razorpay_order_id=callback["razorpay_order_id"], order__user=request.user)
        Order.objects.select_for_update().get(pk=payment.order_id)
        payment.refresh_from_db()
        if payment.order.is_cash_on_delivery:
            return Response({"detail": "This order is payable by cash on delivery."}, status=400)
        if payment.order.items.filter(sku=Product.TEST_RX_SKU).exists() and not razorpay_test_ready():
            return Response({"detail": "This order can only be paid in Razorpay Test Mode."}, status=503)
        if payment.status == PaymentTransaction.Status.SUCCESS:
            return Response({"detail": "Payment already verified.", "order": OrderSerializer(payment.order).data})
        if payment.order.payments.filter(status=PaymentTransaction.Status.SUCCESS).exists():
            return Response({"detail": "This order has already been paid."}, status=409)
        import razorpay
        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        try:
            client.utility.verify_payment_signature(callback)
        except razorpay.errors.SignatureVerificationError:
            return Response({"detail": "Payment verification failed."}, status=400)
        try:
            details = client.payment.fetch(callback["razorpay_payment_id"])
        except Exception:
            logger.exception("Razorpay payment status fetch failed")
            return Response({"detail": "Razorpay did not confirm payment yet. Retry verification from checkout."}, status=502)
        if details.get("order_id") != payment.razorpay_order_id or details.get("amount") != int(payment.amount * 100) or details.get("currency") != payment.currency:
            return Response({"detail": "Payment details do not match this order."}, status=400)
        if details.get("status") != "captured":
            if details.get("status") == "failed":
                payment.status = PaymentTransaction.Status.FAILED
                payment.save(update_fields=["status", "updated_at"])
                return Response({"detail": "Razorpay reported that the payment failed."}, status=400)
            return Response({"detail": "Razorpay has not captured this payment yet. Retry verification shortly."}, status=409)
        payment.razorpay_payment_id = callback["razorpay_payment_id"]
        payment.razorpay_signature = callback["razorpay_signature"]
        payment.method = details.get("method") or "razorpay"
        payment.status = PaymentTransaction.Status.SUCCESS
        payment.save()
        return Response({"detail": "Payment verified.", "order": OrderSerializer(payment.order).data})


class NewsletterSubscribeView(APIView):
    permission_classes = [AllowAny]
    def post(self, request):
        serializer = NewsletterSerializer(data=request.data); serializer.is_valid(raise_exception=True)
        subscriber, created = NewsletterSubscriber.objects.get_or_create(email=serializer.validated_data["email"].lower(), defaults={"is_active": True})
        reactivated = not subscriber.is_active
        if reactivated: subscriber.is_active = True; subscriber.unsubscribed_at = None; subscriber.save()
        if created or reactivated: send_newsletter_welcome_email(subscriber)
        return Response({"detail": "You are subscribed to Hane Pharmacy updates."}, status=201 if created else 200)


class NewsletterUnsubscribeView(APIView):
    permission_classes = [AllowAny]
    def get(self, request, token):
        subscriber = get_object_or_404(NewsletterSubscriber, unsubscribe_token=token)
        if subscriber.is_active:
            subscriber.is_active = False
            subscriber.unsubscribed_at = timezone.now()
            subscriber.save(update_fields=["is_active", "unsubscribed_at", "updated_at"])
            send_newsletter_unsubscribe_email(subscriber)
        return Response({"detail": "You have been unsubscribed."})


class ContactViewSet(viewsets.ModelViewSet):
    serializer_class = ContactMessageSerializer
    def get_queryset(self): return ContactMessage.objects.all() if self.request.user.is_staff_member else ContactMessage.objects.none()
    def get_permissions(self): return [IsAdminRole()] if self.action in {"list", "retrieve", "update", "partial_update", "destroy"} else [AllowAny()]


class CouponViewSet(viewsets.ModelViewSet):
    queryset = Coupon.objects.all()
    serializer_class = CouponSerializer
    def get_permissions(self): return [IsAdminRole()] if self.action in {"create", "update", "partial_update", "destroy"} else [AllowAny()]

    def get_queryset(self):
        return Coupon.objects.all() if self.request.user.is_authenticated and self.request.user.is_staff_member else Coupon.objects.filter(is_active=True, starts_at__lte=timezone.now()).filter(Q(ends_at__isnull=True) | Q(ends_at__gte=timezone.now()))


class UserManagementViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all().order_by("-date_joined")
    serializer_class = UserAdminSerializer
    permission_classes = [IsAdminRole]


class NewsletterManagementViewSet(viewsets.ModelViewSet):
    queryset = NewsletterSubscriber.objects.all().order_by("-created_at")
    serializer_class = NewsletterAdminSerializer
    permission_classes = [IsAdminRole]


class PaymentViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = PaymentTransactionSerializer
    permission_classes = [IsAdminRole]
    queryset = PaymentTransaction.objects.select_related("order", "order__user").all()


class SymptomSearchView(APIView):
    permission_classes = [AllowAny]
    def get(self, request):
        query = request.query_params.get("q", "")
        if not query: return Response([])
        return Response({"disclaimer": "Suggestions are for OTC browsing only and do not replace professional advice.", "products": ProductListSerializer(symptom_search(query), many=True).data})


class ChatbotView(APIView):
    permission_classes = [AllowAny]
    def post(self, request):
        question = str(request.data.get("message", "")).strip()
        if not question: return Response({"detail": "Enter a message."}, status=400)
        answer = chatbot_reply(question)
        ChatLog.objects.create(user=request.user if request.user.is_authenticated else None, session_id=request.data.get("session_id", ""), question=question, answer=answer, intent="faq")
        return Response({"answer": answer, "disclaimer": "Hane Pharmacy's assistant provides general information, not diagnosis or emergency care."})


class ChatLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ChatLog.objects.select_related("user").order_by("-created_at")
    serializer_class = ChatLogSerializer
    permission_classes = [IsAdminRole]


class DashboardView(APIView):
    permission_classes = [IsPharmacistOrAdmin]
    def get(self, request):
        paid = PaymentTransaction.objects.filter(status=PaymentTransaction.Status.SUCCESS)
        return Response({"revenue": paid.aggregate(total=Sum("amount"))["total"] or 0, "orders": Order.objects.count(), "customers": User.objects.filter(role=User.Role.CUSTOMER).count(), "low_stock": ProductListSerializer(Product.objects.filter(stock_quantity__lte=10, is_active=True), many=True).data, "forecast": simple_demand_forecast(), "recent_orders": OrderSerializer(Order.objects.select_related("user").prefetch_related("items", "payments").all()[:6], many=True).data})


class ConfigView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({
            "shop_name": "Hane Pharmacy",
            "razorpay_key": settings.RAZORPAY_KEY_ID,
            "frontend_url": settings.FRONTEND_URL,
            "payment_enabled": bool(settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET),
            "payment_test_mode": razorpay_test_ready(),
            "cash_on_delivery_enabled": True,
        })


class OrderTrackingView(APIView):
    """Public tracking requires both a non-guessable order number and its recipient email; signed-in owners need only the order number."""
    permission_classes = [AllowAny]

    def get(self, request):
        number = request.query_params.get("order_id", "").strip().upper()
        order = get_object_or_404(Order.objects.select_related("user").prefetch_related("items", "payments"), order_number=number)
        owner = request.user.is_authenticated and request.user.id == order.user_id
        matching_email = request.query_params.get("email", "").strip().lower() == order.user.email.lower()
        if not owner and not matching_email:
            return Response({"detail": "Enter the email address used for this order to view tracking."}, status=403)
        payload = OrderSerializer(order).data
        payload["status_display"] = order.get_status_display()
        return Response(payload)

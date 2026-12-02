from decimal import Decimal
from django.test import TestCase
from .ai_services import substitute_recommendations, simple_demand_forecast
from .models import ActiveSalt, Product


class CatalogSafetyTests(TestCase):
    def setUp(self):
        self.a = ActiveSalt.objects.create(name="Ingredient A", slug="ingredient-a")
        self.b = ActiveSalt.objects.create(name="Ingredient B", slug="ingredient-b")

    def product(self, sku, salts, strength="10 mg", form="tablet", price="10.00"):
        product = Product.objects.create(name=sku, slug=sku.lower(), sku=sku, description="Test",
                                         price=Decimal(price), mrp=Decimal(price), stock_quantity=5,
                                         strength=strength, dosage_form=form)
        product.active_salts.set(salts)
        return product

    def test_substitutes_require_exact_composition_strength_and_form(self):
        original = self.product("ORIGINAL", [self.a])
        valid = self.product("VALID", [self.a])
        self.product("COMBINATION", [self.a, self.b])
        self.product("STRENGTH", [self.a], strength="20 mg")
        self.product("FORM", [self.a], form="capsule")
        self.assertEqual(list(substitute_recommendations(original)), [valid])

    def test_no_sales_produces_no_fabricated_forecast(self):
        self.product("UNSOLD", [self.a])
        self.assertEqual(simple_demand_forecast(), [])

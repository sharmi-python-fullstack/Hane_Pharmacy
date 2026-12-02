import re
import textwrap
from pathlib import Path
from xml.sax.saxutils import escape

from django.core.management.base import BaseCommand
from django.utils.text import slugify

from core.models import Product


PALETTES = [
    ("#e6f4f1", "#0f766e", "#d5ebe5"),
    ("#e4f2fb", "#2879a5", "#d3e8f4"),
    ("#f4eafa", "#8056a3", "#e9daf3"),
    ("#fcebf1", "#b7476c", "#f6dbe5"),
    ("#edf2df", "#63833d", "#dfe8c9"),
    ("#fff1df", "#b76a2a", "#f6e1c7"),
]


def _label_lines(value, width, limit):
    lines = textwrap.wrap(value, width=width) or ["Hane Pharmacy"]
    if len(lines) > limit:
        lines = lines[:limit]
        lines[-1] = lines[-1][: max(1, width - 1)].rstrip() + "…"
    return lines


def _product_svg(product):
    palette = PALETTES[(product.pk or 0) % len(PALETTES)]
    background, accent, panel = palette
    title_lines = _label_lines(product.name, 19, 3)
    title_svg = "".join(
        f'<text x="300" y="{286 + index * 36}" text-anchor="middle" class="title">{escape(line)}</text>'
        for index, line in enumerate(title_lines)
    )
    brand = escape(product.brand.name if product.brand else "Hane Pharmacy")
    category = escape(product.category.name if product.category else "Health essentials")
    product_type = escape(product.get_product_type_display().upper())

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="600" height="600" viewBox="0 0 600 600" role="img" aria-labelledby="title description">
  <title id="title">{escape(product.name)} — demonstration artwork</title>
  <desc id="description">Illustrative, non-photographic demo packaging for {escape(product.name)}. Not for dispensing.</desc>
  <defs>
    <linearGradient id="background" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{background}"/><stop offset="1" stop-color="#ffffff"/>
    </linearGradient>
    <filter id="shadow" x="-30%" y="-30%" width="160%" height="170%">
      <feDropShadow dx="0" dy="16" stdDeviation="16" flood-color="#143a36" flood-opacity=".14"/>
    </filter>
  </defs>
  <rect width="600" height="600" rx="36" fill="url(#background)"/>
  <circle cx="92" cy="124" r="44" fill="{panel}" opacity=".8"/>
  <circle cx="506" cy="446" r="74" fill="{panel}" opacity=".7"/>
  <path d="M75 484c70-46 121-42 183-5M372 103c58-33 99-26 145 5" fill="none" stroke="{accent}" stroke-opacity=".16" stroke-width="8" stroke-linecap="round"/>
  <g filter="url(#shadow)">
    <rect x="144" y="106" width="312" height="376" rx="24" fill="#fff" stroke="{accent}" stroke-opacity=".18" stroke-width="2"/>
    <path d="M168 130h264v80H168z" rx="14" fill="{accent}"/>
    <path d="M168 130h264v80H168z" fill="{accent}" opacity=".96"/>
    <text x="300" y="164" text-anchor="middle" class="brand">{brand}</text>
    <text x="300" y="190" text-anchor="middle" class="small-light">HANE PHARMACY · DEMO CATALOG</text>
    <rect x="186" y="232" width="228" height="176" rx="18" fill="{panel}"/>
    <circle cx="300" cy="265" r="22" fill="{accent}" opacity=".16"/>
    <path d="M288 265h24M300 253v24" stroke="{accent}" stroke-width="6" stroke-linecap="round"/>
    {title_svg}
    <text x="300" y="435" text-anchor="middle" class="category">{category}</text>
    <rect x="185" y="452" width="230" height="2" fill="{panel}"/>
    <text x="300" y="472" text-anchor="middle" class="small">{product_type} · DEMO ART</text>
  </g>
  <text x="300" y="552" text-anchor="middle" class="notice">ILLUSTRATION ONLY · NOT A REAL PRODUCT PHOTO</text>
  <style>
    text{{font-family:Arial,Helvetica,sans-serif;fill:#173b38}}
    .brand{{font-size:19px;font-weight:700;fill:#fff}}
    .small-light{{font-size:9px;letter-spacing:1.2px;fill:#fff;opacity:.82}}
    .title{{font-size:21px;font-weight:700}}
    .category{{font-size:12px;fill:#526b67}}
    .small{{font-size:10px;font-weight:700;letter-spacing:1px;fill:{accent}}}
    .notice{{font-size:9px;font-weight:700;letter-spacing:.8px;fill:#64748b}}
  </style>
</svg>"""


class Command(BaseCommand):
    help = "Generate locally bundled illustrative SVG images for the demo product catalog."

    def handle(self, *args, **options):
        repository_root = Path(__file__).resolve().parents[4]
        output_dir = repository_root / "frontend" / "public" / "products"
        output_dir.mkdir(parents=True, exist_ok=True)

        products = Product.objects.select_related("brand", "category").order_by("sku")
        generated = 0
        updated = 0
        for product in products:
            filename = f"{slugify(product.sku) or re.sub(r'[^a-zA-Z0-9_-]', '', product.sku)}.svg"
            (output_dir / filename).write_text(_product_svg(product), encoding="utf-8")
            image_url = f"/products/{filename}"
            if product.image_url != image_url:
                product.image_url = image_url
                product.save(update_fields=["image_url", "updated_at"])
                updated += 1
            generated += 1

        self.stdout.write(self.style.SUCCESS(
            f"Generated {generated} product illustrations in {output_dir}; updated {updated} image URLs."
        ))
        self.stdout.write(self.style.WARNING(
            "These are demo illustrations, not verified product photography."
        ))

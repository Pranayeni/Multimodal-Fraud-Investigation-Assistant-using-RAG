"""
Generates synthetic invoice and transaction-screenshot images to serve as
multimodal evidence for the fraud investigation assistant.

These are simple, programmatically-drawn images (not real documents), good
enough for OCR / vision-model extraction demos.
"""
import random
from datetime import datetime, timedelta

from PIL import Image, ImageDraw, ImageFont

from src import config

random.seed(7)


def _load_font(size=18):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", size)
    except Exception:
        return ImageFont.load_default()


def _load_font_bold(size=20):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
    except Exception:
        return ImageFont.load_default()


INVOICES = [
    {
        "filename": "invoice_legit_001.png",
        "merchant": "Best Buy Electronics",
        "invoice_no": "INV-88213",
        "date": "2025-03-14",
        "items": [("Wireless Mouse", 1, 24.99), ("USB-C Cable", 2, 9.99), ("Laptop Stand", 1, 39.99)],
        "suspicious": False,
    },
    {
        "filename": "invoice_suspicious_002.png",
        "merchant": "GlobalGiftCards",
        "invoice_no": "INV-00042",
        "date": "2025-04-02",
        "items": [("Gift Card Bundle", 5, 500.00)],
        "suspicious": True,  # total mismatch injected below
    },
    {
        "filename": "invoice_legit_003.png",
        "merchant": "Marriott Hotels",
        "invoice_no": "INV-77621",
        "date": "2025-05-20",
        "items": [("2 Nights - Deluxe Room", 1, 410.00), ("Room Service", 1, 38.50)],
        "suspicious": False,
    },
]

SCREENSHOTS = [
    {
        "filename": "screenshot_transfer_001.png",
        "app_name": "SecureBank Mobile",
        "txn_type": "Wire Transfer",
        "amount": "$4,750.00",
        "to": "Unknown Recipient - Acct ****9981",
        "time": "03:47 AM",
        "status": "Completed",
    },
    {
        "filename": "screenshot_login_002.png",
        "app_name": "SecureBank Mobile",
        "txn_type": "New Device Login",
        "amount": "N/A",
        "to": "N/A",
        "time": "11:58 PM",
        "status": "New device - Unregistered Device (Lagos, NG)",
    },
]


def _draw_invoice(spec: dict):
    width, height = 700, 500
    img = Image.new("RGB", (width, height), color="white")
    draw = ImageDraw.Draw(img)
    font = _load_font(16)
    font_bold = _load_font_bold(22)

    draw.text((30, 25), spec["merchant"], fill="black", font=font_bold)
    draw.text((30, 60), f"Invoice #: {spec['invoice_no']}", fill="black", font=font)
    draw.text((30, 82), f"Date: {spec['date']}", fill="black", font=font)
    draw.line((30, 110, 670, 110), fill="black", width=2)

    y = 130
    draw.text((30, y), "Item", fill="black", font=font)
    draw.text((420, y), "Qty", fill="black", font=font)
    draw.text((480, y), "Unit Price", fill="black", font=font)
    draw.text((580, y), "Line Total", fill="black", font=font)
    y += 25
    draw.line((30, y, 670, y), fill="gray", width=1)
    y += 15

    computed_total = 0.0
    for name, qty, price in spec["items"]:
        line_total = qty * price
        computed_total += line_total
        draw.text((30, y), name, fill="black", font=font)
        draw.text((420, y), str(qty), fill="black", font=font)
        draw.text((480, y), f"${price:,.2f}", fill="black", font=font)
        draw.text((580, y), f"${line_total:,.2f}", fill="black", font=font)
        y += 28

    y += 15
    draw.line((30, y, 670, y), fill="black", width=2)
    y += 15

    if spec["suspicious"]:
        # Inject a total that does NOT match the line items -- a classic
        # tampered-invoice red flag for the vision model to catch.
        displayed_total = computed_total * 1.6
    else:
        displayed_total = computed_total

    draw.text((480, y), "TOTAL:", fill="black", font=font_bold)
    draw.text((580, y), f"${displayed_total:,.2f}", fill="black", font=font_bold)

    return img


def _draw_screenshot(spec: dict):
    width, height = 400, 700
    img = Image.new("RGB", (width, height), color="#0d1b2a")
    draw = ImageDraw.Draw(img)
    font = _load_font(16)
    font_bold = _load_font_bold(20)
    accent = "#e63946" if "Unknown" in spec["to"] or "Unregistered" in spec["status"] else "#2a9d8f"

    draw.text((20, 30), spec["app_name"], fill="white", font=font_bold)
    draw.line((20, 65, 380, 65), fill="gray", width=1)

    draw.text((20, 100), spec["txn_type"], fill="white", font=font_bold)
    draw.text((20, 140), f"Amount: {spec['amount']}", fill="white", font=font)
    draw.text((20, 170), f"To/Details: {spec['to']}", fill="white", font=font)
    draw.text((20, 200), f"Time: {spec['time']}", fill="white", font=font)

    draw.rectangle((20, 240, 380, 300), outline=accent, width=2)
    draw.text((30, 260), f"Status: {spec['status']}", fill=accent, font=font)

    return img


def generate_images():
    output_paths = []
    for spec in INVOICES:
        img = _draw_invoice(spec)
        path = config.IMAGES_DIR / spec["filename"]
        img.save(path)
        output_paths.append(path)

    for spec in SCREENSHOTS:
        img = _draw_screenshot(spec)
        path = config.IMAGES_DIR / spec["filename"]
        img.save(path)
        output_paths.append(path)

    print(f"Generated {len(output_paths)} evidence images in {config.IMAGES_DIR}")
    return output_paths


if __name__ == "__main__":
    generate_images()

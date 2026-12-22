"""Field extraction and normalization; intentionally conservative."""
from datetime import datetime
from decimal import Decimal, InvalidOperation
import re

LABELS = {
    "invoice_number": r"^\s*Invoice\s*:[ \t]*(.+)$",
    "vendor": r"^\s*Vendor\s*:[ \t]*(.+)$",
    "invoice_date": r"^\s*Date\s*:[ \t]*(.+)$",
    "currency": r"^\s*Currency\s*:[ \t]*(.+)$",
    "subtotal": r"^\s*Subtotal\s*:[ \t]*(.+)$",
    "tax": r"^\s*Tax\s*:[ \t]*(.+)$",
    "total": r"^\s*Total\s*:[ \t]*(.+)$",
}


ALIASES = {
    "Invoice": r"invoice\s*(?:number|no\.?|#)",
    "Date": r"invoice\s*date|dated",
    "Vendor": r"vendor\s*name|supplier",
    "Subtotal": r"sub[\s-]+total",
    "Total": r"grand\s*total|total\s*amount",
    "Tax": r"gst",
}
ANY_LABEL = "|".join([*ALIASES.values(), "invoice", "vendor", "date", "currency",
                      "subtotal", "tax", "total"])


def standardize_labels(text: str) -> str:
    """Put each labelled field on its own line and rename known label variants."""
    text = re.sub(rf"(?<=\S)[ \t]+(?=(?:{ANY_LABEL})\s*:)", "\n", text, flags=re.I)
    for name, pattern in ALIASES.items():
        text = re.sub(rf"^[ \t]*(?:{pattern})[ \t]*:", f"{name}:", text, flags=re.I | re.M)
    return text


def _find(text: str, pattern: str):
    match = re.search(pattern, text, flags=re.IGNORECASE | re.MULTILINE)
    return match.group(1).strip() if match else None


def normalize_date(value: str | None) -> str | None:
    if not value or re.search(r"\[|\]|\?|not supplied|unknown", value, re.I):
        return None
    value = value.strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def normalize_amount(value: str | None) -> str | None:
    if not value or re.search(r"[?*]|[A-Za-z]", value):
        return None
    cleaned = value.replace(",", "").strip()
    try:
        amount = Decimal(cleaned)
    except InvalidOperation:
        return None
    if not amount.is_finite() or amount < 0 or amount.as_tuple().exponent < -2:
        return None
    return format(amount.quantize(Decimal("0.01")), ".2f")


def extract_invoice(text: str) -> dict:
    text = standardize_labels(text)
    raw = {field: _find(text, pattern) for field, pattern in LABELS.items()}
    vendor = raw["vendor"]
    return {
        "invoice_number": raw["invoice_number"],
        "vendor": vendor,
        "vendor_normalized": re.sub(r"\s+", " ", vendor).strip().casefold() if vendor else None,
        "invoice_date": normalize_date(raw["invoice_date"]),
        "currency": raw["currency"].upper() if raw["currency"] else None,
        "subtotal": normalize_amount(raw["subtotal"]),
        "tax": normalize_amount(raw["tax"]),
        "total": normalize_amount(raw["total"]),
        "raw_fields": raw,
    }

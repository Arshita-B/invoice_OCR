from datetime import date
from decimal import Decimal

REQUIRED = ("invoice_number", "vendor", "invoice_date", "currency", "subtotal", "tax", "total")
MIN_FIELD_CONFIDENCE = 85.0


def validate_invoice(record: dict, confidences: dict[str, float] | None = None) -> list[str]:
    reasons = []
    for field in REQUIRED:
        if not record.get(field):
            reasons.append(f"Missing or unreadable required field: {field}")
    if record.get("currency") and record["currency"] != "INR":
        reasons.append(f"Unsupported or unexpected currency: {record['currency']}")
    if all(record.get(field) is not None for field in ("subtotal", "tax", "total")):
        if Decimal(record["subtotal"]) + Decimal(record["tax"]) != Decimal(record["total"]):
            reasons.append("Subtotal + tax does not equal total")
    if record.get("invoice_date") and date.fromisoformat(record["invoice_date"]) > date.today():
        reasons.append("Invoice date is in the future")
    if record.get("total") and Decimal(record["total"]) == 0:
        reasons.append("Total must be greater than zero")
    for field, confidence in (confidences or {}).items():
        if field in REQUIRED and confidence >= 0 and confidence < MIN_FIELD_CONFIDENCE:
            reasons.append(
                f"Low OCR confidence for {field}: {confidence:.1f}% "
                f"(minimum {MIN_FIELD_CONFIDENCE:.0f}%)"
            )
    return reasons

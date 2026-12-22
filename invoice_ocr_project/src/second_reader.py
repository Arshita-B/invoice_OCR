"""Optional AI second reader: PaddleOCR models run locally through RapidOCR.

It only reads the original image. It never edits pixels or fills in values.
"""
import re

from .extractor import extract_invoice
from .validator import REQUIRED

_engine = None


def read_text(image_path) -> str:
    global _engine
    if _engine is None:
        from rapidocr_onnxruntime import RapidOCR
        _engine = RapidOCR()
    result, _ = _engine(str(image_path))
    lines = []  # [centre_y, height, [(x, text)]]
    for box, text, _score in sorted(result or [], key=lambda r: sum(p[1] for p in r[0])):
        y = sum(p[1] for p in box) / 4
        height = max(p[1] for p in box) - min(p[1] for p in box)
        if lines and abs(y - lines[-1][0]) < 0.6 * min(height, lines[-1][1]):
            lines[-1][2].append((box[0][0], text))
        else:
            lines.append([y, height, [(box[0][0], text)]])
    return "\n".join(" ".join(t for _, t in sorted(parts)) for _, _, parts in lines)


def _comparable(field, value):
    if value and field in ("vendor", "invoice_number"):
        return re.sub(r"\s+", "", value).casefold()  # the model often drops spaces
    return value


def apply_second_reading(record, confidences, reasons, second_text):
    """Return (reasons, second_record). The primary record is never changed."""
    second = extract_invoice(second_text)
    differ = [f for f in REQUIRED
              if _comparable(f, record.get(f)) != _comparable(f, second.get(f))]
    if differ:
        return reasons + [f"Second reader disagrees on: {', '.join(differ)}"], second
    only_low_confidence = all(r.startswith("Low OCR confidence") for r in reasons)
    if only_low_confidence and all(record.get(f) for f in REQUIRED):
        return [], second
    return reasons, second


def needs_second_reading(confidences, reasons) -> bool:
    return bool(reasons) or any(f not in confidences for f in REQUIRED)

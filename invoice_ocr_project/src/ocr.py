
"""Local OCR wrapper with image preprocessing and multiple OCR attempts."""

from pathlib import Path
from PIL import Image, ImageOps, ImageEnhance, ImageFilter
import pytesseract


LABEL_ALIASES = {
    "invoice_number": {"invoice"},
    "vendor": {"vendor"},
    "invoice_date": {"date", "dated"},
    "currency": {"currency"},
    "subtotal": {"subtotal"},
    "tax": {"tax"},
    "total": {"total"},
}


def preprocess_images(image: Image.Image) -> list[Image.Image]:
    """Create different image versions to improve OCR recognition."""

    # Original image converted to grayscale
    gray = ImageOps.grayscale(image)

    # Upscale image to make characters easier to recognize
    enlarged = gray.resize(
        (gray.width * 2, gray.height * 2),
        Image.Resampling.LANCZOS
    )

    # Improve contrast and sharpen characters
    enhanced = ImageOps.autocontrast(enlarged)
    enhanced = ImageEnhance.Sharpness(enhanced).enhance(2.0)
    enhanced = ImageEnhance.Contrast(enhanced).enhance(1.5)

    # Create a black-and-white threshold version
    threshold = enhanced.point(
        lambda pixel: 255 if pixel > 160 else 0
    )

    return [
        image.convert("RGB"),
        enhanced.convert("RGB"),
        threshold.convert("RGB")
    ]


def normalize_label(text: str) -> str:
    """Normalize OCR label text for matching."""

    return text.lower().strip(" :;,.()")


def extract_confidences(data: dict) -> dict[str, float]:
    """Associate Tesseract word confidence with invoice field values."""

    words = []

    for i, token in enumerate(data["text"]):
        token = token.strip()

        if not token:
            continue

        try:
            confidence = float(data["conf"][i])
        except (TypeError, ValueError):
            confidence = -1.0

        words.append({
            "text": token,
            "confidence": confidence,
            "line": (
                data["block_num"][i],
                data["par_num"][i],
                data["line_num"][i]
            )
        })

    confidences = {}

    for field, aliases in LABEL_ALIASES.items():

        for index, word in enumerate(words):

            label = normalize_label(word["text"])

            if label not in aliases:
                continue

            value_words = []

            # Collect only value words following this label
            # on the same OCR line, stopping at another field label.
            for next_word in words[index + 1:]:

                if next_word["line"] != word["line"]:
                    break

                next_label = normalize_label(next_word["text"])

                if any(
                    next_label in field_aliases
                    for field_aliases in LABEL_ALIASES.values()
                ):
                    break

                if next_word["confidence"] >= 0:
                    value_words.append(next_word["confidence"])

            if value_words:
                confidences[field] = min(value_words)
                break
            # A heading such as "INVOICE" may match the alias but have no
            # value on its line. Keep searching for the actual "Invoice: ..."
            # label instead of stopping at the heading.

    return confidences


def run_ocr(image_path: Path) -> tuple[str, dict[str, float]]:
    """Run OCR using multiple preprocessing and segmentation options."""

    image = Image.open(image_path).convert("RGB")

    image_versions = preprocess_images(image)

    # Different page segmentation modes
    psm_modes = ["--psm 6", "--psm 4", "--psm 11"]

    best_text = ""
    best_confidences = {}

    best_score = (-1, -1.0)

    for processed_image in image_versions:

        for config in psm_modes:

            try:
                data = pytesseract.image_to_data(
                    processed_image,
                    config=config,
                    output_type=pytesseract.Output.DICT
                )

                text = pytesseract.image_to_string(
                    processed_image,
                    config=config
                )

                confidences = extract_confidences(data)

                valid_scores = [
                    score for score in confidences.values()
                    if score >= 0
                ]

                average_confidence = (
                    sum(valid_scores) / len(valid_scores)
                    if valid_scores else 0.0
                )

                # Prefer more recognized fields, then higher confidence
                score = (
                    len(confidences),
                    average_confidence
                )

                if score > best_score:
                    best_score = score
                    best_text = text
                    best_confidences = confidences

            except Exception as exc:
                print(f"OCR attempt failed ({config}): {exc}")

    if not best_text.strip():
        raise RuntimeError("Tesseract could not extract any text.")

    return best_text, best_confidences

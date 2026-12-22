# Synthetic invoice OCR test pack

All images are synthetic and contain no real customer or financial information.

| File | Scenario | Expected validation behaviour |
|---|---|---|
| 01_valid_clean.png | Clear complete invoice | Valid |
| 02_valid_moderate.png | Mild blur and reduced contrast | Ideally valid; confidence may vary |
| 03_duplicate_original.png | First occurrence of QA-203 | Valid |
| 04_duplicate_copy.png | Same invoice under another filename | Must not create a second invoice record; both scans should be traceable |
| 05_missing_date.png | Date omitted | needs_review: missing date |
| 06_total_mismatch.png | Subtotal + tax differs from total | needs_review: arithmetic mismatch |
| 07_unsupported_currency.png | USD instead of INR | needs_review: unsupported currency |
| 08_low_quality.png | Strong blur and downscaling | May need review; OCR result is intentionally uncertain |

Run from your project root:

```bash
python -m src.main --input invoice_test_pack/invoices --output test_pack_output --db test_pack.sqlite3
```

Use a fresh database for a clean baseline. Inspect `extracted.json`, `needs_review.json`, and `raw_ocr/`.

Expected behaviours are guidance, not guaranteed OCR outputs. Results can vary by Tesseract version, image processing and environment. The poor-quality case is intended to test safe review handling.

# Local Invoice OCR and Data Extraction System

## Highlights

Local OCR with validation and traceable SQLite storage, plus extras: an optional AI second reader that cross-checks doubtful invoices without inventing values, a conflicting-duplicate guard, blur feedback, human review and an accuracy script.

## Project Overview

A Python-based command-line application that processes invoice images using local OCR, extracts relevant invoice information, validates the extracted data and stores valid invoice records in an SQLite database.

The application also saves raw OCR text, maintains source-image traceability, detects duplicate invoices and generates JSON reports for extracted and review-required records.

## Key Features

- Local invoice text extraction using Tesseract OCR.
- Image preprocessing to improve text readability.
- Multiple OCR attempts using different page segmentation modes.
- Extraction of seven fields: invoice number, vendor, invoice date, currency, subtotal, tax and total.
- Date and monetary value normalization.
- AI/deep learning was used through RapidOCR as a Second Reader.
- Financial validation using `Subtotal + Tax = Total`.
- Optional field-level OCR confidence checks.
- Automatic identification of incomplete, inconsistent or uncertain records.
- SQLite database storage with duplicate invoice prevention.
- Separate tracking of source images and raw OCR text.
- JSON reports containing extracted information and validation results.
- Individual image error handling so processing can continue when an image fails.
- Updating of data in json after human review and human entered values.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application and processing logic |
| Tesseract OCR | Local text recognition |
| Pytesseract | Python integration with Tesseract |
| Pillow | Image processing and enhancement |
| Regular Expressions | Invoice field extraction |
| Decimal | Accurate monetary calculations |
| SQLite | Persistent invoice and source-scan storage |
| JSON | Extraction and validation reports |
| Pytest | Automated testing |

## Implementation

### 1. OCR and Image Preprocessing

The application uses Tesseract OCR through Pytesseract to extract text from invoice images.

Images undergo preprocessing operations such as grayscale conversion, resizing, contrast enhancement, sharpening and thresholding.

Multiple OCR attempts are performed using different page segmentation modes (`PSM 6`, `PSM 4` and `PSM 11`). The application selects the most suitable OCR output based on the number of fields with associated confidence information and average confidence.

Raw OCR text is saved separately for each source image.

### 2. Data Extraction and Normalization

The extracted text is processed using label-based regular expressions to identify:

- Invoice number
- Vendor name
- Invoice date
- Currency
- Subtotal
- Tax
- Total

Dates are normalized into ISO format, monetary amounts are parsed using Python's `Decimal` type, and vendor names are normalized for consistent database matching.

### 3. Validation and OCR Confidence

The application checks that all required fields are present and verifies the financial calculation:

`Subtotal + Tax = Total`

Unsupported currencies, missing fields and arithmetic mismatches are flagged for manual review.

Tesseract's word-level confidence values are associated with extracted fields wherever available. An available field confidence score below the configured 85% threshold triggers a review flag.

Confidence is optional; a field does not need to have a confidence score to be processed. Missing confidence alone does not invalidate an invoice.

### 4. Database Storage and Duplicate Detection

SQLite maintains two primary tables:

- **invoices:** Stores validated invoice information.
- **source_scans:** Stores source filenames and raw OCR text, with an optional reference to the corresponding invoice.

A composite unique constraint on normalized vendor name and invoice number prevents duplicate invoice records.

When the same invoice appears in multiple images, the existing invoice record is reused while each source image remains separately traceable.

### 5. JSON Reporting and Error Handling

The application generates:

- `extracted.json` containing extracted fields, validation status, review reasons and database references.
- `needs_review.json` containing records requiring manual verification.
- Individual raw OCR text files for source images.

Each image is processed independently. An OCR or processing failure is recorded without stopping the remaining batch.

## Project Structure

```text
invoice_ocr_project/
│
├── src/
│   ├── main.py          # CLI entry point and pipeline orchestration
│   ├── ocr.py           # Image preprocessing and OCR execution
│   ├── extractor.py     # Invoice field extraction and normalization
│   ├── validator.py     # Required-field and financial validation
│   └── database.py      # SQLite operations and duplicate handling
│
├── fixtures/            # Four original invoice images
│
├── invoice_test_pack/
│   └── invoices/        # Additional invoice test images
│
├── my_test_invoices/    # Separate custom invoice input
│
├── tests/
│   └── test_pipeline.py # Automated pipeline tests
│
├── output/              # Original fixture results
├── test_pack_output/    # Additional test-pack results
├── my_test_output/      # Custom invoice results
│
├── schema.sql           # Database schema
├── requirements.txt     # Python dependencies
└── README.md
```

## Setup

### 1. Install Tesseract OCR

`pip` installs only the Python wrapper, so install the Tesseract program separately.

- Windows: run the UB Mannheim Tesseract installer and add its install folder (usually `C:\Program Files\Tesseract-OCR`) to PATH.
- Ubuntu/Debian: `sudo apt install tesseract-ocr`
- macOS: `brew install tesseract`

Open a new terminal and check the installation with `tesseract --version`.

### 2. Install Python dependencies

```bash
pip install -r requirements.txt
```

## Running the Application

```bash
python -m src.main --input fixtures --output output --db invoices.sqlite3
```

Additional test pack (8 PNG images):

```bash
python -m src.main --input invoice_test_pack/invoices --output test_pack_output --db test_pack.sqlite3
```

The input, output and database paths can be changed with these arguments.

## Running the Tests

```bash
python -m pytest
```

The tests cover valid-field validation, duplicate and repeated imports, incomplete or ambiguous input, low confidence and confidence-label matching, plus the new label, date, duplicate, correction, second-reader and blur checks. They use fixed inputs, so they do not depend on the OCR version.

## Assumptions

- Invoice images are in a supported format (PNG, JPG, JPEG, TIF, TIFF, WEBP) and accessible from the input directory.
- Invoices contain the labels Invoice, Vendor, Date, Currency, Subtotal, Tax and Total.
- INR is the supported currency.
- Dates and amounts follow the formats supported by the extraction logic.
- The total is expected to equal subtotal plus tax.
- Duplicates are identified by normalized vendor name and invoice number.
- OCR runs locally using Tesseract; no external OCR API is required.

## Limitations

- Extraction relies on structured labels and may miss unstructured layouts or unsupported date and amount formats.
- Only INR is supported; other currencies are flagged for review.
- Blurry, skewed, noisy or low-resolution images may give incomplete or wrong text.
- The 85% confidence threshold is a heuristic and does not guarantee a value is correct.
- OCR variations in vendor name or invoice number may hide a duplicate.
- Flagged invoices need manual verification and correction before being treated as valid.

## AI Second Reader (AI/deep learning was used through RapidOCR, optional)

```bash
pip install -r requirements-ai.txt
python -m src.main --input fixtures --output output --db invoices.sqlite3 --second-reader
```

PaddleOCR models run locally through RapidOCR. It runs only when an invoice fails a check or lacks a confidence score. It never edits the image or fills in values. Disagreement sends the invoice to review; full agreement can clear a low-confidence flag. Both readings are kept.

## Unfinished Parts

- The alternative-layout gaps listed under Other Checks.

## Human Review

```bash
python -m src.review --input fixtures --output output --db invoices.sqlite3
```

Use the same paths as the main run. Confirmed corrections that pass validation and the duplicate check are saved to SQLite and logged in `review_log.json`.

completed: `extracted.json` and `needs_review.json` are successfully refreshed after a correction. Running `src.main` again can also unlink a corrected scan.

## Other Checks

- A repeat vendor and invoice number with different details is flagged, not linked.
- Future dates and zero totals are flagged.
- Labels such as `Invoice No`, `Dated`, `Supplier`, `Sub Total`, `GST` and `Grand Total` are accepted, including two labelled fields on one line. Some layouts still fail: `|` separators, `GST (18%)` and dates such as `15-Jan-2026`.
- A scan that fails to read and looks blurry asks for a rescan.

## Accuracy

```bash
python -m src.evaluate output/extracted.json test_pack_output/extracted.json my_test_output/extracted.json
```

On 12 readable synthetic images, all seven fields matched `ground_truth.json`. The unreadable image is excluded. This small clean set does not show accuracy on real invoices.
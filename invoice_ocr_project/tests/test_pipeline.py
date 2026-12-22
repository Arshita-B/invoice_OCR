from pathlib import Path
import sqlite3

from src.database import connect, save_scan, save_valid_invoice
from src.extractor import extract_invoice
from src.validator import validate_invoice
from src.ocr import extract_confidences

VALID_TEXT = """Invoice: TNM-101
Vendor: Acme Office Supplies
Date: 2026-10-01
Currency: INR
Subtotal: 1,200.50
Tax: 216.09
Total: 1,416.59
"""


def test_valid_fields_and_amount_equation():
    record = extract_invoice(VALID_TEXT)
    assert record["invoice_date"] == "2026-10-01"
    assert record["subtotal"] == "1200.50"
    assert record["total"] == "1416.59"
    assert validate_invoice(record) == []


def test_duplicate_invoice_and_repeated_import_are_idempotent(tmp_path):
    db = connect(tmp_path / "test.sqlite3")
    record = extract_invoice(VALID_TEXT)
    first_id = save_valid_invoice(db, record)
    second_id = save_valid_invoice(db, record)
    save_scan(db, "invoice-101.webp", VALID_TEXT, first_id)
    save_scan(db, "invoice-101-copy.webp", VALID_TEXT, second_id)
    # Re-running the same source file updates its scan row instead of adding one.
    save_scan(db, "invoice-101-copy.webp", VALID_TEXT, second_id)
    db.commit()
    assert first_id == second_id
    assert db.execute("SELECT COUNT(*) FROM invoices").fetchone()[0] == 1
    assert db.execute("SELECT COUNT(*) FROM source_scans").fetchone()[0] == 2
    db.close()


def test_incomplete_and_ambiguous_record_goes_to_review():
    text = """Invoice: TNM-103
Vendor: Gamma Paper Co
Date: [not supplied]
Currency: INR
Subtotal: 1000.00
Tax: 180.00
Total: 11?0.00
"""
    record = extract_invoice(text)
    reasons = validate_invoice(record)
    assert record["invoice_date"] is None
    assert record["total"] is None
    assert any("invoice_date" in reason for reason in reasons)
    assert any("total" in reason for reason in reasons)


def test_low_confidence_total_is_flagged_even_if_math_matches():
    record = extract_invoice(VALID_TEXT)
    reasons = validate_invoice(record, {"total": 79.0})
    assert any("Low OCR confidence for total" in reason for reason in reasons)


def test_confidence_skips_heading_only_invoice_match():
    # The first INVOICE token is a document heading; the second is the label
    # whose following value token should provide the confidence.
    data = {
        "text": ["INVOICE", "Invoice", "TNM-101"],
        "conf": ["96", "98", "91"],
        "block_num": [1, 2, 2],
        "par_num": [1, 1, 1],
        "line_num": [1, 1, 1],
    }
    confidences = extract_confidences(data)
    assert confidences["invoice_number"] == 91.0

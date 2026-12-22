from PIL import Image, ImageFilter

from src.database import connect, find_conflict, save_valid_invoice
from src.extractor import extract_invoice
from src.quality import is_blurry
from src.review import submit_correction
from src.second_reader import apply_second_reading
from src.validator import validate_invoice

TEXT = """Invoice No: A-1 Dated: 2026-01-05
Supplier: Acme Traders
Currency: INR
Sub Total: 100.00
GST: 18.00
Grand Total: 118.00
"""


def test_label_variants_and_two_fields_per_line():
    record = extract_invoice(TEXT)
    assert (record["invoice_number"], record["invoice_date"], record["total"]) == (
        "A-1", "2026-01-05", "118.00")
    assert validate_invoice(record) == []


def test_future_date_is_flagged():
    record = extract_invoice(TEXT.replace("2026", "2999"))
    assert "Invoice date is in the future" in validate_invoice(record)


def test_conflicting_duplicate_and_human_correction(tmp_path):
    db = connect(tmp_path / "t.sqlite3")
    record = extract_invoice(TEXT)
    save_valid_invoice(db, record)
    assert find_conflict(db, record) == []
    assert find_conflict(db, {**record, "total": "999.00"})
    values = {**record, "invoice_number": "A-2", "total": "999.00"}
    assert submit_correction(db, "x.png", values)
    assert submit_correction(db, "x.png", {**values, "total": "118.00"}) == []


def test_second_reader_never_changes_values():
    record = extract_invoice(TEXT)
    low = ["Low OCR confidence for total: 70.0% (minimum 85%)"]
    assert apply_second_reading(record, {}, low, TEXT)[0] == []
    reasons, _ = apply_second_reading(record, {}, [], TEXT.replace("118.00", "418.00"))
    assert reasons and record["total"] == "118.00"


def test_blur_detection(tmp_path):
    image = Image.open("invoice_test_pack/invoices/01_valid_clean.png").convert("L")
    image.save(tmp_path / "sharp.png")
    image.filter(ImageFilter.GaussianBlur(3)).save(tmp_path / "blur.png")
    assert not is_blurry(tmp_path / "sharp.png")
    assert is_blurry(tmp_path / "blur.png")

import sqlite3
from pathlib import Path

SCHEMA = Path(__file__).resolve().parents[1] / "schema.sql"


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA.read_text(encoding="utf-8"))
    return connection


def save_valid_invoice(connection, record: dict) -> int:
    connection.execute(
        """INSERT INTO invoices
        (invoice_number, vendor, vendor_normalized, invoice_date, currency, subtotal, tax, total)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(vendor_normalized, invoice_number) DO NOTHING""",
        (record["invoice_number"], record["vendor"], record["vendor_normalized"],
         record["invoice_date"], record["currency"], record["subtotal"], record["tax"], record["total"]),
    )
    row = connection.execute(
        "SELECT id FROM invoices WHERE vendor_normalized=? AND invoice_number=?",
        (record["vendor_normalized"], record["invoice_number"]),
    ).fetchone()
    return row[0]


def save_scan(connection, filename: str, raw_text: str, invoice_id: int | None) -> None:
    connection.execute(
        """INSERT INTO source_scans(source_filename, raw_ocr_text, invoice_id)
        VALUES (?, ?, ?)
        ON CONFLICT(source_filename) DO UPDATE SET
            raw_ocr_text=excluded.raw_ocr_text, invoice_id=excluded.invoice_id""",
        (filename, raw_text, invoice_id),
    )


def find_conflict(connection, record: dict) -> list[str]:
    """Same vendor and invoice number as a stored invoice, but different details."""
    fields = ("invoice_date", "currency", "subtotal", "tax", "total")
    row = connection.execute(
        f"SELECT {', '.join(fields)} FROM invoices WHERE vendor_normalized=? AND invoice_number=?",
        (record["vendor_normalized"], record["invoice_number"]),
    ).fetchone()
    differ = [f for f, old in zip(fields, row or ()) if old != record[f]]
    return [f"Conflicting duplicate, differs in: {', '.join(differ)}"] if differ else []

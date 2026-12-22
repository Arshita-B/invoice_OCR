'''
"""Human review: python -m src.review --input fixtures --output output --db invoices.sqlite3"""
import argparse
import json
from pathlib import Path

from .database import connect, find_conflict, save_scan, save_valid_invoice
from .extractor import extract_invoice
from .validator import REQUIRED, validate_invoice

NAMES = {"invoice_number": "Invoice", "vendor": "Vendor", "invoice_date": "Date",
         "currency": "Currency", "subtotal": "Subtotal", "tax": "Tax", "total": "Total"}


def submit_correction(connection, filename, values):
    """Revalidate human-approved values; save only if every check passes."""
    text = "\n".join(f"{NAMES[f]}: {values.get(f) or ''}" if values.get(f) else ""
                     for f in REQUIRED)
    record = extract_invoice(text)
    reasons = validate_invoice(record) or find_conflict(connection, record)
    if reasons:
        return reasons
    row = connection.execute("SELECT raw_ocr_text FROM source_scans WHERE source_filename=?",
                             (filename,)).fetchone()
    save_scan(connection, filename, row[0] if row else "", save_valid_invoice(connection, record))
    connection.commit()
    return []


def main():
    parser = argparse.ArgumentParser(description="Correct invoices flagged for review")
    parser.add_argument("--input", type=Path, default=Path("fixtures"))
    parser.add_argument("--output", type=Path, default=Path("output"))
    parser.add_argument("--db", type=Path, default=Path("invoices.sqlite3"))
    args = parser.parse_args()
    items = json.loads((args.output / "needs_review.json").read_text(encoding="utf-8"))
    log_path = args.output / "review_log.json"
    log = json.loads(log_path.read_text(encoding="utf-8")) if log_path.exists() else []
    connection = connect(args.db)
    try:
        for item in items:
            name = item["source_filename"]
            print(f"\nOpen the image: {args.input / name}")
            for reason in item["review_reasons"]:
                print(f"  - {reason}")
            if input("Review it? [y/N] ").strip().lower() != "y":
                continue
            record = item.get("record", {})
            second = item.get("second_reading", {})
            values = {}
            print("Press Enter to keep a value, or type the value shown on the invoice.")
            for field in REQUIRED:
                old = record.get(field) or ""
                hint = f" (second reader: {second[field]})" if second.get(field) else ""
                values[field] = input(f"  {field} [{old}]{hint}: ").strip() or old
            if input("Do these match the image? [y/N] ").strip().lower() != "y":
                continue
            reasons = submit_correction(connection, name, values)
            print("Saved." if not reasons else "Not saved: " + "; ".join(reasons))
            log.append({"source_filename": name, "values": values,
                        "saved": not reasons, "reasons": reasons})
    finally:
        connection.close()
        log_path.write_text(json.dumps(log, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

    '''

#NEW REVIEW FILE
"""Human review: python -m src.review --input fixtures --output output --db invoices.sqlite3"""
import argparse
import json
from pathlib import Path

from .database import connect, find_conflict, save_scan, save_valid_invoice
from .extractor import extract_invoice
from .validator import REQUIRED, validate_invoice

NAMES = {"invoice_number": "Invoice", "vendor": "Vendor", "invoice_date": "Date",
         "currency": "Currency", "subtotal": "Subtotal", "tax": "Tax", "total": "Total"}


def _write_json(path, data):
    """Write through a temporary file so a report is never left half-written."""
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
    temporary.replace(path)


def _load_reports(output_dir, filename):
    extracted = json.loads((output_dir / "extracted.json").read_text(encoding="utf-8"))
    review = json.loads((output_dir / "needs_review.json").read_text(encoding="utf-8"))
    entry = next((e for e in extracted if e["source_filename"] == filename), None)
    if entry is None:
        raise ValueError(f"{filename} is not in {output_dir / 'extracted.json'}")
    return extracted, review, entry


def submit_correction(connection, filename, values, output_dir=None):
    """Revalidate human-approved values; save only if every check passes.

    With output_dir, the JSON reports are updated after the database commit.
    """
    text = "\n".join(f"{NAMES[f]}: {values.get(f) or ''}" if values.get(f) else ""
                     for f in REQUIRED)
    record = extract_invoice(text)
    reasons = validate_invoice(record) or find_conflict(connection, record)
    if reasons:
        return reasons
    if output_dir:  # fail before saving if the reports are missing or do not match
        extracted, review, entry = _load_reports(output_dir, filename)
    row = connection.execute("SELECT raw_ocr_text FROM source_scans WHERE source_filename=?",
                             (filename,)).fetchone()
    invoice_id = save_valid_invoice(connection, record)
    save_scan(connection, filename, row[0] if row else "", invoice_id)
    connection.commit()
    if output_dir:
        entry.update({"record": record, "status": "valid", "review_reasons": [],
                      "database_invoice_id": invoice_id})
        _write_json(output_dir / "extracted.json", extracted)
        _write_json(output_dir / "needs_review.json",
                    [e for e in review if e["source_filename"] != filename])
    return []


def main():
    parser = argparse.ArgumentParser(description="Correct invoices flagged for review")
    parser.add_argument("--input", type=Path, default=Path("fixtures"))
    parser.add_argument("--output", type=Path, default=Path("output"))
    parser.add_argument("--db", type=Path, default=Path("invoices.sqlite3"))
    args = parser.parse_args()
    for path in (args.output / "extracted.json", args.output / "needs_review.json", args.db):
        if not path.is_file():
            parser.error(f"{path} not found: use the same --output and --db as the main run")
    items = json.loads((args.output / "needs_review.json").read_text(encoding="utf-8"))
    log_path = args.output / "review_log.json"
    log = json.loads(log_path.read_text(encoding="utf-8")) if log_path.exists() else []
    connection = connect(args.db)
    try:
        for item in items:
            name = item["source_filename"]
            print(f"\nOpen the image: {args.input / name}")
            for reason in item["review_reasons"]:
                print(f"  - {reason}")
            if input("Review it? [y/N] ").strip().lower() != "y":
                continue
            record = item.get("record", {})
            second = item.get("second_reading", {})
            values = {}
            print("Press Enter to keep a value, or type the value shown on the invoice.")
            for field in REQUIRED:
                old = record.get(field) or ""
                hint = f" (second reader: {second[field]})" if second.get(field) else ""
                values[field] = input(f"  {field} [{old}]{hint}: ").strip() or old
            if input("Do these match the image? [y/N] ").strip().lower() != "y":
                continue
            reasons = submit_correction(connection, name, values, args.output)
            print("Saved." if not reasons else "Not saved: " + "; ".join(reasons))
            log.append({"source_filename": name, "values": values,
                        "saved": not reasons, "reasons": reasons})
    finally:
        connection.close()
        log_path.write_text(json.dumps(log, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
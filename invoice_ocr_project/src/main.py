import argparse
import json
from pathlib import Path

from .database import connect, find_conflict, save_scan, save_valid_invoice
from .extractor import extract_invoice
from .ocr import run_ocr
from .quality import is_blurry
from .second_reader import apply_second_reading, needs_second_reading, read_text
from .validator import REQUIRED, validate_invoice

SUPPORTED = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp"}


def process_directory(input_dir: Path, output_dir: Path, db_path: Path,
                      second_reader: bool = False) -> dict:
    if not input_dir.exists():
        raise FileNotFoundError(
            f"Input directory does not exist: {input_dir}"
        )
    raw_dir = output_dir / "raw_ocr"
    raw_dir.mkdir(parents=True, exist_ok=True)
    results = []
    connection = connect(db_path)
    try:
        for image_path in sorted(p for p in input_dir.iterdir() if p.suffix.lower() in SUPPORTED):
            entry = {"source_filename": image_path.name, "status": "needs_review", "review_reasons": []}
            try:
                raw_text, confidences = run_ocr(image_path)
                 #if run_ocr() raises expection, directly jumps to expection without creating the txt file
                 
                (raw_dir / f"{image_path.stem}.txt").write_text(raw_text, encoding="utf-8")
                record = extract_invoice(raw_text)
                reasons = validate_invoice(record, confidences)
                entry.update({"record": record, "ocr_confidence": confidences,
                              "review_reasons": reasons})
                if second_reader and needs_second_reading(confidences, reasons):
                    try:
                        second_text = read_text(image_path)
                        (raw_dir / f"{image_path.stem}.second.txt").write_text(
                            second_text, encoding="utf-8")
                        reasons, second = apply_second_reading(
                            record, confidences, reasons, second_text)
                        entry["second_reading"] = second
                    except Exception as exc:
                        print(f"Second reader unavailable for {image_path.name}: {exc}")
                if not reasons:
                    reasons = find_conflict(connection, record)
                if reasons and any(not record.get(f) for f in REQUIRED) and is_blurry(image_path):
                    reasons.append("Image is too blurry: please rescan")
                entry["review_reasons"] = reasons
                invoice_id = None
                if not reasons:
                    invoice_id = save_valid_invoice(connection, record)
                    entry["status"] = "valid"
                    entry["database_invoice_id"] = invoice_id
                save_scan(connection, image_path.name, raw_text, invoice_id)
            except Exception as exc:
                error_message = (
                    f"Processing failed: {type(exc).__name__}: {exc}"
                )

                entry["review_reasons"] = [error_message]
                if is_blurry(image_path):
                    entry["review_reasons"].append("Image is too blurry: please rescan")

    # Create a diagnostic file if OCR failed
                raw_file = raw_dir / f"{image_path.stem}.txt"

                if not raw_file.exists():
                    raw_file.write_text(
                    f"OCR FAILED\n{error_message}\n",
                        encoding="utf-8"
                    )

                try:
                    save_scan(connection, image_path.name, "", None)
                except Exception:
                    pass
            results.append(entry)
        connection.commit()
    finally:
        connection.close()

    review = [item for item in results if item["status"] != "valid"]
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "extracted.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    (output_dir / "needs_review.json").write_text(json.dumps(review, indent=2), encoding="utf-8")
    return {"processed": len(results), "valid_scans": len(results) - len(review),
            "needs_review": len(review), "results": results}


def main():
    parser = argparse.ArgumentParser(description="Extract and validate invoice scans with local OCR")
    parser.add_argument("--input", type=Path, default=Path("fixtures"))
    parser.add_argument("--output", type=Path, default=Path("output"))
    parser.add_argument("--db", type=Path, default=Path("invoices.sqlite3"))
    parser.add_argument("--second-reader", action="store_true",
                        help="check doubtful invoices with a local AI OCR model")
    args = parser.parse_args()
    summary = process_directory(args.input, args.output, args.db,
                                args.second_reader)
    print(json.dumps({k: v for k, v in summary.items() if k != "results"}, indent=2))


if __name__ == "__main__":
    main()

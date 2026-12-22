CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_number TEXT NOT NULL,
    vendor TEXT NOT NULL,
    vendor_normalized TEXT NOT NULL,
    invoice_date TEXT NOT NULL,
    currency TEXT NOT NULL,
    subtotal TEXT NOT NULL,
    tax TEXT NOT NULL,
    total TEXT NOT NULL,
    UNIQUE(vendor_normalized, invoice_number)
);

CREATE TABLE IF NOT EXISTS source_scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_filename TEXT NOT NULL UNIQUE,
    raw_ocr_text TEXT NOT NULL,
    invoice_id INTEGER REFERENCES invoices(id)
);

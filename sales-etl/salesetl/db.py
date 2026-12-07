import sqlite3
from pathlib import Path

import pandas as pd

SCHEMA = """
CREATE TABLE IF NOT EXISTS penjualan (
    order_id TEXT NOT NULL,
    tanggal  TEXT NOT NULL,
    kota     TEXT NOT NULL,
    produk   TEXT NOT NULL,
    qty      INTEGER NOT NULL CHECK (qty > 0),
    harga    REAL NOT NULL CHECK (harga > 0),
    total    REAL NOT NULL,
    PRIMARY KEY (order_id, produk)
);
CREATE TABLE IF NOT EXISTS ingest_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file TEXT NOT NULL,
    dibaca INTEGER NOT NULL,
    masuk INTEGER NOT NULL,
    ditolak INTEGER NOT NULL,
    sudah_ada INTEGER NOT NULL,
    waktu TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_penjualan_tanggal ON penjualan(tanggal);
"""


def connect(path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    return conn


def insert_rows(conn: sqlite3.Connection, df: pd.DataFrame) -> int:
    """Masukkan baris; yang kuncinya sudah ada dilewati. Return jumlah yang benar-benar masuk."""
    if df.empty:
        return 0
    cols = ["order_id", "tanggal", "kota", "produk", "qty", "harga", "total"]
    rows = [
        (str(r.order_id), r.tanggal, str(r.kota), str(r.produk), int(r.qty), float(r.harga), float(r.total))
        for r in df[cols].itertuples(index=False)
    ]
    before = conn.total_changes
    conn.executemany("INSERT OR IGNORE INTO penjualan VALUES (?,?,?,?,?,?,?)", rows)
    conn.commit()
    return conn.total_changes - before


def log_ingest(conn, file, dibaca, masuk, ditolak, sudah_ada):
    conn.execute(
        "INSERT INTO ingest_log (file, dibaca, masuk, ditolak, sudah_ada) VALUES (?,?,?,?,?)",
        (file, dibaca, masuk, ditolak, sudah_ada),
    )
    conn.commit()

import argparse
import logging
from pathlib import Path

import pandas as pd

from . import db, report
from .cleaning import SchemaError, clean
from .sample import generate

log = logging.getLogger("salesetl")


def ingest_folder(conn, folder: Path, rejects_dir: Path | None = None) -> dict:
    total = {"dibaca": 0, "masuk": 0, "ditolak": 0, "sudah_ada": 0}
    for path in sorted(folder.glob("*.csv")):
        try:
            raw = pd.read_csv(path, dtype=str)
            bersih, ditolak = clean(raw)
        except (SchemaError, pd.errors.ParserError, pd.errors.EmptyDataError) as e:
            log.error("%s dilewati: %s", path.name, e)
            continue
        masuk = db.insert_rows(conn, bersih)
        sudah_ada = len(bersih) - masuk
        db.log_ingest(conn, path.name, len(raw), masuk, len(ditolak), sudah_ada)
        if rejects_dir is not None and len(ditolak):
            rejects_dir.mkdir(parents=True, exist_ok=True)
            ditolak.to_csv(rejects_dir / f"ditolak_{path.name}", index=False)
        log.info("%s: dibaca %d, masuk %d, ditolak %d, sudah ada %d, duplikat dibuang %d",
                 path.name, len(raw), masuk, len(ditolak), sudah_ada, bersih.attrs.get("duplikat_dibuang", 0))
        for k, v in zip(total, (len(raw), masuk, len(ditolak), sudah_ada)):
            total[k] += v
    return total


def main(argv=None):
    p = argparse.ArgumentParser(prog="salesetl", description="ETL data penjualan CSV ke SQLite + laporan Excel")
    p.add_argument("--db", default="penjualan.db")
    sub = p.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("sample", help="buat data mentah tiruan")
    g.add_argument("folder", type=Path)

    i = sub.add_parser("ingest", help="baca semua CSV di folder lalu masukkan ke database")
    i.add_argument("folder", type=Path)
    i.add_argument("--rejects", type=Path, default=None, help="folder untuk menyimpan baris yang ditolak")

    r = sub.add_parser("report", help="buat laporan Excel dari database")
    r.add_argument("--out", type=Path, default=Path("laporan/laporan_penjualan.xlsx"))

    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    if args.cmd == "sample":
        for f in generate(args.folder):
            log.info("dibuat %s", f)
        return 0

    conn = db.connect(args.db)
    try:
        if args.cmd == "ingest":
            if not args.folder.is_dir():
                log.error("folder tidak ada: %s", args.folder)
                return 1
            t = ingest_folder(conn, args.folder, args.rejects)
            log.info("TOTAL: %s", t)
        else:
            out = report.write_excel(report.build_tables(conn), args.out)
            log.info("laporan disimpan di %s", out)
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

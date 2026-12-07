import tempfile
import unittest
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

from salesetl import db, report
from salesetl.cleaning import SchemaError, clean
from salesetl.cli import ingest_folder, main


def contoh(**ubah):
    base = {"order_id": ["A1"], "tanggal": ["2025-03-01"], "kota": [" malang "],
            "produk": ["Kopi  Arabika 250g"], "qty": ["2"], "harga": ["10000"]}
    base.update({k: [v] for k, v in ubah.items()})
    return pd.DataFrame(base)


class TestCleaning(unittest.TestCase):
    def test_baris_valid_dirapikan(self):
        bersih, ditolak = clean(contoh())
        self.assertEqual(len(ditolak), 0)
        row = bersih.iloc[0]
        self.assertEqual(row["kota"], "Malang")
        self.assertEqual(row["produk"], "Kopi Arabika 250g")
        self.assertEqual(row["total"], 20000)

    def test_alasan_penolakan(self):
        kasus = {
            "qty": ("-1", "qty tidak valid"),
            "tanggal": ("31/02/2025", "tanggal tidak valid"),
            "harga": ("abc", "harga tidak valid"),
            "kota": ("   ", "field teks kosong"),
        }
        for kolom, (nilai, alasan) in kasus.items():
            with self.subTest(kolom=kolom):
                bersih, ditolak = clean(contoh(**{kolom: nilai}))
                self.assertEqual(len(bersih), 0)
                self.assertEqual(ditolak.iloc[0]["alasan"], alasan)

    def test_qty_pecahan_ditolak(self):
        bersih, ditolak = clean(contoh(qty="1.5"))
        self.assertEqual(len(bersih), 0)
        self.assertEqual(ditolak.iloc[0]["alasan"], "qty tidak valid")

    def test_duplikat_dibuang(self):
        df = pd.concat([contoh(), contoh()], ignore_index=True)
        bersih, _ = clean(df)
        self.assertEqual(len(bersih), 1)
        self.assertEqual(bersih.attrs["duplikat_dibuang"], 1)

    def test_kolom_hilang(self):
        with self.assertRaises(SchemaError):
            clean(contoh().drop(columns=["harga"]))


class TestDb(unittest.TestCase):
    def test_insert_idempoten(self):
        bersih, _ = clean(contoh())
        conn = db.connect(":memory:")
        self.assertEqual(db.insert_rows(conn, bersih), 1)
        self.assertEqual(db.insert_rows(conn, bersih), 0)
        n = conn.execute("SELECT COUNT(*) FROM penjualan").fetchone()[0]
        self.assertEqual(n, 1)


class TestEndToEnd(unittest.TestCase):
    def test_ingest_dua_kali_tidak_menggandakan(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            dbfile = str(tmp / "t.db")
            self.assertEqual(main(["--db", dbfile, "sample", str(tmp / "raw")]), 0)
            conn = db.connect(dbfile)
            t1 = ingest_folder(conn, tmp / "raw", tmp / "rej")
            n1 = conn.execute("SELECT COUNT(*) FROM penjualan").fetchone()[0]
            t2 = ingest_folder(conn, tmp / "raw")
            n2 = conn.execute("SELECT COUNT(*) FROM penjualan").fetchone()[0]
            self.assertGreater(t1["masuk"], 0)
            self.assertGreater(t1["ditolak"], 0)
            self.assertEqual(n1, n2)
            self.assertEqual(t2["masuk"], 0)
            self.assertTrue(any((tmp / "rej").glob("ditolak_*.csv")))
            conn.close()

    def test_laporan_excel(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            dbfile = str(tmp / "t.db")
            main(["--db", dbfile, "sample", str(tmp / "raw")])
            main(["--db", dbfile, "ingest", str(tmp / "raw")])
            out = tmp / "out" / "lap.xlsx"
            self.assertEqual(main(["--db", dbfile, "report", "--out", str(out)]), 0)
            wb = load_workbook(out)
            self.assertEqual(wb.sheetnames, ["Omzet Bulanan", "Produk Terlaris", "Per Kota"])
            ws = wb["Per Kota"]
            self.assertGreater(ws.max_row, 1)

    def test_total_laporan_sama_dengan_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            dbfile = str(tmp / "t.db")
            main(["--db", dbfile, "sample", str(tmp / "raw")])
            main(["--db", dbfile, "ingest", str(tmp / "raw")])
            conn = db.connect(dbfile)
            total_db = conn.execute("SELECT SUM(total) FROM penjualan").fetchone()[0]
            tabel = report.build_tables(conn)
            self.assertAlmostEqual(tabel["Omzet Bulanan"]["omzet"].sum(), total_db)
            self.assertAlmostEqual(tabel["Produk Terlaris"]["omzet"].sum(), total_db)
            self.assertAlmostEqual(tabel["Per Kota"]["omzet"].sum(), total_db)
            conn.close()


if __name__ == "__main__":
    unittest.main()

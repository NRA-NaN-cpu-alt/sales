# sales-etl

Script ETL buat data penjualan. Baca CSV dari satu folder, dibersihin, dimasukin ke SQLite, terus bikin laporan Excel dari query SQL.

Data contohnya dibuat sendiri oleh `salesetl/sample.py` dan sengaja dibikin kotor (tanggal ngaco, qty minus, harga kosong, baris dobel, spasi nyasar) biar bagian cleaning-nya ada yang dikerjain.

## Jalanin

```
pip install -r requirements.txt

python -m salesetl sample data/raw
python -m salesetl ingest data/raw --rejects data/ditolak
python -m salesetl report --out laporan/laporan.xlsx

python -m unittest discover -s tests
```

## Hasil di data contoh

3 file x 410 baris = 1230 baris dibaca, 1152 masuk database, 50 ditolak, sisanya duplikat. Baris yang ditolak disimpan di `data/ditolak/` lengkap sama alasannya, jadi nggak hilang gitu aja.

Kalau `ingest` dijalanin lagi di folder yang sama, baris baru yang masuk 0. Soalnya primary key-nya `(order_id, produk)` dan insert-nya pakai `INSERT OR IGNORE`.

Laporan Excel isinya omzet per bulan, produk terlaris, dan rekap per kota.

## Catatan
- Cuma support CSV dan SQLite.
- Kalau order yang sama dikirim ulang dengan qty beda, yang dipakai versi pertama.
- Belum ada jadwal otomatis, nanti bisa pakai cron.
- Ada bug yang ketemu pas bikin test: kota yang isinya spasi doang lolos validasi. Udah diperbaiki.

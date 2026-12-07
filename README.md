# sales etl

Script ETL ini buat data penjualan. baca dulu CSV dari 1 folder, dibersihin, dimasukin ke SQLite, terus bikin laporan Excel dari query SQL.
Data contohnya dibuat sendiri dari salesetl/sample.py dan sengaja dibikin acak (tanggal, qty minus, harga kosong, baris dobel, spasi berantakan) biar bagian cleaningnya ada yang dikerjain.

## run

```
pip install -r requirements.txt

python -m salesetl sample data/raw
python -m salesetl ingest data/raw --rejects data/ditolak
python -m salesetl report --out laporan/laporan.xlsx

python -m unittest discover -s tests
```

## Hasil data

3 file x 410 baris = 1230 baris dibaca, 1152 masuk database, 50 ditolak, sisanya duplikat. Baris yang ditolak disimpan di data/ditolak/ sama alasannya, jadi gak ilang gitu aja.

Kalau ingest dijalanin lagi di folder yang sama, baris baru yang masuk 0. Soalnya primary keynya (order_id, produk)dan insert nya pakai INSERT OR IGNORE.

Laporan Excel isinya omzet per bulan, produk terlaris, dan rekap per kota.

## EVALUASIIIIIII
- skripnya support CSV dan SQLite.
- Kalau order yang sama dikirim ulang dengan qty beda, yang dipakai versi pertama.
- Belum ada jadwal otomatis, nanti bisa pakai cron.
- Ada bug yang ketemu pas bikin test: kota yang isinya spasi doang lolos validasi. Udah diperbaiki.


IKAN HIU MELONPAT-LONPAT.. CAKEP (isi sendiri) 

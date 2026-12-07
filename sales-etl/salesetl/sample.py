"""Pembuat data mentah tiruan, sengaja dikotori supaya tahap cleaning ada kerjanya."""
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

KOTA = ["Surabaya", "Malang", "Sidoarjo", "Gresik", "Jember"]
PRODUK = {"Kopi Arabika 250g": 85000, "Teh Hijau 100g": 40000, "Gula Aren 500g": 32000,
          "Madu Hutan 300ml": 95000, "Cokelat Batang": 28000}


def generate(folder: str | Path, files: int = 3, rows: int = 400, seed: int = 1) -> list[Path]:
    rng = random.Random(seed)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    awal = date(2025, 1, 1)
    out = []
    nomor = 1
    for f in range(files):
        data = []
        for _ in range(rows):
            produk = rng.choice(list(PRODUK))
            data.append({
                "order_id": f"ORD{nomor:05d}",
                "tanggal": (awal + timedelta(days=rng.randint(0, 179))).isoformat(),
                "kota": rng.choice(KOTA),
                "produk": produk,
                "qty": rng.choice([1, 1, 2, 3, 5]),
                "harga": PRODUK[produk],
            })
            nomor += 1
        df = pd.DataFrame(data)
        # kotori datanya: spasi/huruf besar kecil, nilai rusak, duplikat
        df.loc[df.sample(15, random_state=f).index, "kota"] = "  surabaya "
        df.loc[df.sample(6, random_state=f + 10).index, "qty"] = -1
        df.loc[df.sample(6, random_state=f + 20).index, "tanggal"] = "31/02/2025"
        df.loc[df.sample(4, random_state=f + 30).index, "harga"] = None
        df = pd.concat([df, df.sample(10, random_state=f + 40)], ignore_index=True)
        path = folder / f"penjualan_{f + 1}.csv"
        df.to_csv(path, index=False)
        out.append(path)
    return out

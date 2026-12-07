import pandas as pd

REQUIRED = ["order_id", "tanggal", "kota", "produk", "qty", "harga"]


class SchemaError(ValueError):
    pass


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Bersihkan satu batch data mentah.

    Mengembalikan (bersih, ditolak). Baris yang ditolak diberi kolom `alasan`
    supaya bisa diperiksa, bukan hilang begitu saja.
    """
    kurang = [c for c in REQUIRED if c not in df.columns]
    if kurang:
        raise SchemaError(f"kolom wajib tidak ada: {kurang}")

    df = df[REQUIRED].copy()
    for col in ["order_id", "kota", "produk"]:
        # string kosong setelah strip dianggap tidak ada isinya
        df[col] = df[col].astype("string").str.strip().replace("", pd.NA)
    df["kota"] = df["kota"].str.title()
    # nama produk dibiarkan apa adanya (ada satuan seperti 250g), cukup rapikan spasi ganda
    df["produk"] = df["produk"].str.replace(r"\s+", " ", regex=True)

    df["tanggal"] = pd.to_datetime(df["tanggal"], errors="coerce", format="%Y-%m-%d")
    df["qty"] = pd.to_numeric(df["qty"], errors="coerce")
    df["harga"] = pd.to_numeric(df["harga"], errors="coerce")

    # alasan penolakan: aturan yang lebih awal menang
    alasan = pd.Series("", index=df.index, dtype="object")
    aturan = [
        (df[["order_id", "kota", "produk"]].isna().any(axis=1), "field teks kosong"),
        (df["tanggal"].isna(), "tanggal tidak valid"),
        (df["qty"].isna() | (df["qty"] <= 0) | (df["qty"] % 1 != 0), "qty tidak valid"),
        (df["harga"].isna() | (df["harga"] <= 0), "harga tidak valid"),
    ]
    for mask, teks in aturan:
        alasan = alasan.mask(mask.fillna(True) & (alasan == ""), teks)

    ditolak = df[alasan != ""].assign(alasan=alasan[alasan != ""])
    bersih = df[alasan == ""].copy()

    sebelum = len(bersih)
    bersih = bersih.drop_duplicates(subset=["order_id", "produk"], keep="first")
    bersih.attrs["duplikat_dibuang"] = sebelum - len(bersih)

    bersih["qty"] = bersih["qty"].astype(int)
    bersih["total"] = bersih["qty"] * bersih["harga"]
    bersih["tanggal"] = bersih["tanggal"].dt.strftime("%Y-%m-%d")
    return bersih.reset_index(drop=True), ditolak.reset_index(drop=True)

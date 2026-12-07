import sqlite3
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

QUERIES = {
    "Omzet Bulanan": """
        SELECT substr(tanggal, 1, 7) AS bulan,
               COUNT(DISTINCT order_id) AS jumlah_order,
               SUM(qty) AS unit_terjual,
               SUM(total) AS omzet
        FROM penjualan GROUP BY bulan ORDER BY bulan
    """,
    "Produk Terlaris": """
        SELECT produk, SUM(qty) AS unit_terjual, SUM(total) AS omzet,
               ROUND(100.0 * SUM(total) / (SELECT SUM(total) FROM penjualan), 1) AS persen_omzet
        FROM penjualan GROUP BY produk ORDER BY omzet DESC
    """,
    "Per Kota": """
        SELECT kota, COUNT(DISTINCT order_id) AS jumlah_order, SUM(total) AS omzet,
               ROUND(SUM(total) * 1.0 / COUNT(DISTINCT order_id)) AS rata_rata_per_order
        FROM penjualan GROUP BY kota ORDER BY omzet DESC
    """,
}


def build_tables(conn: sqlite3.Connection) -> dict[str, pd.DataFrame]:
    return {nama: pd.read_sql_query(q, conn) for nama, q in QUERIES.items()}


def write_excel(tables: dict[str, pd.DataFrame], path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        for nama, df in tables.items():
            df.to_excel(writer, sheet_name=nama, index=False)
            ws = writer.sheets[nama]
            for cell in ws[1]:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor="305496")
                cell.alignment = Alignment(horizontal="center")
            for i, col in enumerate(df.columns, start=1):
                isi = [len(str(col))] + [len(f"{v:,.0f}") if isinstance(v, (int, float)) else len(str(v)) for v in df[col]]
                ws.column_dimensions[get_column_letter(i)].width = max(isi) + 3
                if df[col].dtype.kind in "fi" and col != "persen_omzet":
                    for row in ws.iter_rows(min_row=2, min_col=i, max_col=i):
                        row[0].number_format = "#,##0"
            ws.freeze_panes = "A2"
    return path

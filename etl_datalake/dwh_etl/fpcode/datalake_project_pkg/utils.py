"""
utils.py
=========
Helper umum untuk pipeline data lake.

load_any(path) membaca file mentah dengan format APAPUN (selama termasuk
SUPPORTED_EXT: .xlsx/.xls/.csv/.json) dan mengembalikan pandas DataFrame.
Ini yang memenuhi ketentuan "data lake harus bisa menerima input minimal
xlsx, csv, dan json" -- satu fungsi, format apapun, tinggal panggil.
"""
from pathlib import Path
import pandas as pd


def load_any(path: Path) -> pd.DataFrame:
    suffix = path.suffix.lower()

    if suffix in (".xlsx", ".xls"):
        return pd.read_excel(path)

    if suffix == ".csv":
        return pd.read_csv(path)

    if suffix == ".json":
        # File JSON kita berbentuk list-of-records (lihat generate_twitter_reviews.py)
        return pd.read_json(path)

    raise ValueError(f"Format tidak didukung: {suffix} ({path.name})")


def word_count(series: pd.Series) -> pd.Series:
    """Hitung jumlah kata per baris teks. Dipakai untuk filter outlier tweet."""
    return series.astype(str).str.split().str.len()

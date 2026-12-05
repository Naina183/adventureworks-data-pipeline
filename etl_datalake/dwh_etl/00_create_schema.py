"""
STEP 0 - Buat schema staging + dwh (drop & recreate, clean slate).

Pola pipeline ini = FULL RELOAD batch: tiap full run schema dibangun ulang
dari nol, jadi hasilnya selalu deterministik & gampang di-defend.
"""

from pathlib import Path

from config import get_engine

SQL_DIR = Path(__file__).resolve().parent / "sql"
FILES = ["01_create_staging.sql", "02_create_dwh.sql"]


def main():
    engine = get_engine()
    with engine.begin() as conn:
        for fname in FILES:
            sql = (SQL_DIR / fname).read_text()
            print(f"  -> menjalankan {fname}")
            conn.exec_driver_sql(sql)   # exec_driver_sql: kirim raw, multi-statement OK
    print("OK: schema staging + dwh berhasil dibuat.")


if __name__ == "__main__":
    main()

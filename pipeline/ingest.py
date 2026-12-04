"""Extract + load: download the raw Online Retail CSV and load it, untouched, into DuckDB."""

import urllib.request
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = ROOT / "data" / "raw" / "online_retail.csv"
SOURCE_URL = (
    "https://raw.githubusercontent.com/databricks/Spark-The-Definitive-Guide/"
    "master/data/retail-data/all/online-retail-dataset.csv"
)


def download(path: Path = RAW_CSV) -> Path:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        print(f"Downloading raw data to {path} ...")
        urllib.request.urlretrieve(SOURCE_URL, path)
    return path


def load_raw(con: duckdb.DuckDBPyConnection, csv_path: Path | None = None) -> int:
    """Load the CSV as text-typed columns into raw.transactions (types are fixed in staging)."""
    csv_path = csv_path or download()
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    con.execute(
        """
        CREATE OR REPLACE TABLE raw.transactions AS
        SELECT *, current_timestamp AS _loaded_at
        FROM read_csv(?, header = true, all_varchar = true, encoding = 'latin-1')
    """,
        [str(csv_path)],
    )
    return con.execute("SELECT count(*) FROM raw.transactions").fetchone()[0]

import os
from pathlib import Path
import mysql.connector
import pandas as pd


TABLE_COLUMNS = {
    "accounts": [
        "customer_id",
        "first_name",
        "last_name",
        "address_1",
        "address_2",
        "city",
        "state",
        "zip",
        "join_date",
    ],
    "products": [
        "product_id",
        "product_code",
        "product_description",
    ],
    "transactions": [
        "transaction_id",
        "transaction_date",
        "product_id",
        "product_code",
        "product_description",
        "quantity",
        "account_id",
    ],
}


def get_connection(database: str | None = None):
  """Create a fresh MySQL connection."""
  config = {
      "host": os.getenv("MYSQL_HOST", "localhost"),
      "port": int(os.getenv("MYSQL_PORT", "3306")),
      "user": os.getenv("MYSQL_USER", "root"),
      "password": os.environ.get("MYSQL_PASSWORD", "mysqlmysql"),
      "connection_timeout": 30,
  }
  if database:
    config["database"] = database
  return mysql.connector.connect(**config)


def init_database_and_tables() -> None:
  """Create database, tables, and reset existing rows cleanly."""
  with get_connection() as init_conn:
    with init_conn.cursor() as init_cur:
      init_cur.execute("CREATE DATABASE IF NOT EXISTS mydatabase")
    init_conn.commit()

  with get_connection(database="mydatabase") as conn:
    with conn.cursor() as cur:
      cur.execute("""
          CREATE TABLE IF NOT EXISTS accounts (
              customer_id INT PRIMARY KEY,
              first_name VARCHAR(100),
              last_name VARCHAR(100),
              address_1 VARCHAR(100),
              address_2 VARCHAR(100),
              city VARCHAR(100),
              state VARCHAR(100),
              zip INT,
              join_date DATE
          )
      """)

      cur.execute("""
          CREATE TABLE IF NOT EXISTS products (
              product_id INT PRIMARY KEY,
              product_code INT,
              product_description VARCHAR(1000)
          )
      """)

      cur.execute("""
          CREATE TABLE IF NOT EXISTS transactions (
              transaction_id VARCHAR(50) PRIMARY KEY,
              transaction_date DATE,
              product_id INT,
              product_code INT,
              product_description VARCHAR(1000),
              quantity INT,
              account_id INT,
              FOREIGN KEY (product_id) REFERENCES products(product_id),
              FOREIGN KEY (account_id) REFERENCES accounts(customer_id)
          )
      """)

      cur.execute("SET FOREIGN_KEY_CHECKS = 0")
      cur.execute("TRUNCATE TABLE accounts")
      cur.execute("TRUNCATE TABLE products")
      cur.execute("TRUNCATE TABLE transactions")
      cur.execute("SET FOREIGN_KEY_CHECKS = 1")

    conn.commit()
    print("Database and tables ready!")


def prepare_rows(df: pd.DataFrame, expected_cols: list[str]) -> list[tuple]:
  """Clean column names, select expected columns, and convert NaN to None."""
  df.columns = [str(col).strip() for col in df.columns]

  missing_cols = [col for col in expected_cols if col not in df.columns]
  if missing_cols:
    raise ValueError(f"Missing expected columns: {missing_cols}")

  filtered_df = df[expected_cols].copy()
  filtered_df = filtered_df.where(pd.notna(filtered_df), None)

  rows = [
      tuple(None if pd.isna(val) else val for val in row)
      for row in filtered_df.itertuples(index=False, name=None)
  ]
  return rows


def ingest_csv_files(data_dir: Path) -> None:
  """Ingest CSV files in parent-first foreign key order."""
  if not data_dir.exists() or not data_dir.is_dir():
    print(f"Directory not found: {data_dir}")
    return

  priority_order = ["accounts.csv", "products.csv", "transactions.csv"]
  all_csvs = [f for f in sorted(os.listdir(data_dir)) if f.endswith(".csv")]
  ordered_files = [f for f in priority_order if f in all_csvs] + [
      f for f in all_csvs if f not in priority_order
  ]

  if not ordered_files:
    print(f"No CSV files found in '{data_dir}'.")
    return

  with get_connection(database="mydatabase") as conn:
    with conn.cursor() as cur:
      for filename in ordered_files:
        table_name = Path(filename).stem
        expected_cols = TABLE_COLUMNS.get(table_name)

        if not expected_cols:
          print(f"Skipping file '{filename}' (no schema mapping found).")
          continue

        csv_path = data_dir / filename
        df = pd.read_csv(csv_path)
        rows = prepare_rows(df, expected_cols)

        if not rows:
          print(f"Skipping empty file: {filename}")
          continue

        placeholders = ", ".join(["%s"] * len(expected_cols))
        col_list = ", ".join(expected_cols)
        insert_sql = (
            f"INSERT INTO {table_name} ({col_list}) VALUES ({placeholders})"
        )

        batch_size = 1000
        for i in range(0, len(rows), batch_size):
          cur.executemany(insert_sql, rows[i : i + batch_size])

        print(f"Inserted rows for table '{table_name}': {len(rows)}")

    conn.commit()


def main() -> None:
  data_dir = Path("data")
  init_database_and_tables()
  ingest_csv_files(data_dir)


if __name__ == "__main__":
  main()
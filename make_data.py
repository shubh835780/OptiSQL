"""Generate a realistic synthetic e-commerce database with deliberately slow queries.

Run:  python make_data.py [--rows N]

Default: 100k customers, 1M orders. The schema deliberately leaves out
several indexes so OptiSQL has real problems to find. Everything
is synthetic -- safe to commit a generated sample, and regenerating is cheap.

    You own the numbers: after this runs, try
        SELECT * FROM orders WHERE customer_id = 12345;
    and feel how slow a full table scan on 1M rows is. That slowness is
    exactly what the agent will later diagnose and fix.
"""

import argparse
import os
import random
import sqlite3
from datetime import datetime, timedelta

from faker import Faker

# Allow the host (e.g. the VS Code extension) to override the output path.
def default_db_path() -> str:
    return os.environ.get("OPTISQL_DB_PATH", "shop.db")


def make_connection(db_path: str) -> sqlite3.Connection:
    """Open the target database file with fast bulk-insert settings."""
    con = sqlite3.connect(db_path)
    con.execute("PRAGMA journal_mode = WAL")
    con.execute("PRAGMA synchronous = OFF")  # fine for synthetic data
    return con


def build_schema(cur: sqlite3.Cursor) -> None:
    """Create the e-commerce schema.

    Intentionally missing indexes on orders.customer_id, orders.order_date,
    orders.status, and order_items.order_id. A production schema would have
    them; leaving them out gives the agent obvious wins to find.
    """
    cur.executescript(
        """
        CREATE TABLE customers (
            id         INTEGER PRIMARY KEY,
            name       TEXT NOT NULL,
            email      TEXT NOT NULL,
            country    TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE products (
            id       INTEGER PRIMARY KEY,
            name     TEXT NOT NULL,
            category TEXT NOT NULL,
            price    REAL NOT NULL
        );

        CREATE TABLE orders (
            id          INTEGER PRIMARY KEY,
            customer_id INTEGER NOT NULL,
            order_date  TEXT NOT NULL,
            status      TEXT NOT NULL
        );

        CREATE TABLE order_items (
            id         INTEGER PRIMARY KEY,
            order_id   INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity   INTEGER NOT NULL
        );
        """
    )


def generate(n_customers: int, n_orders: int, seed: int = 42) -> None:
    """Generate the dataset into shop.db using batched inserts."""
    random.seed(seed)
    fake = Faker()
    Faker.seed(seed)

    con = make_connection(default_db_path())
    cur = con.cursor()
    build_schema(cur)

    BATCH = 10_000

    print("Inserting customers...")
    for start in range(0, n_customers, BATCH):
        cur.executemany(
            "INSERT INTO customers (name, email, country, created_at) VALUES (?, ?, ?, ?)",
            [
                (fake.name(), fake.email(), fake.country(), str(fake.date()))
                for _ in range(min(BATCH, n_customers - start))
            ],
        )

    print("Inserting products...")
    n_products = max(500, n_orders // 2_000)
    categories = ["Electronics", "Clothing", "Home", "Books", "Toys", "Sports"]
    for start in range(0, n_products, BATCH):
        cur.executemany(
            "INSERT INTO products (name, category, price) VALUES (?, ?, ?)",
            [
                (fake.word().capitalize(), random.choice(categories), round(random.uniform(1, 500), 2))
                for _ in range(min(BATCH, n_products - start))
            ],
        )

    print(f"Inserting {n_orders:,} orders...")
    start_date = datetime(2020, 1, 1)
    end_date = datetime(2025, 12, 31)
    span_days = (end_date - start_date).days
    statuses = ["pending", "paid", "shipped", "delivered", "cancelled"]

    def rand_order_row():
        return (
            random.randint(1, n_customers),
            (start_date + timedelta(days=random.randint(0, span_days))).date().isoformat(),
            random.choice(statuses),
        )

    for start in range(0, n_orders, BATCH):
        cur.executemany(
            "INSERT INTO orders (customer_id, order_date, status) VALUES (?, ?, ?)",
            [rand_order_row() for _ in range(min(BATCH, n_orders - start))],
        )

    print("Inserting order_items...")
    n_items = int(n_orders * 1.6)
    for start in range(0, n_items, BATCH):
        cur.executemany(
            "INSERT INTO order_items (order_id, product_id, quantity) VALUES (?, ?, ?)",
            [
                (random.randint(1, n_orders), random.randint(1, n_products), random.randint(1, 5))
                for _ in range(min(BATCH, n_items - start))
            ],
        )

    con.commit()
    con.close()
    print(f"Done. Wrote {n_customers:,} customers, {n_products:,} products, "
          f"{n_orders:,} orders, {n_items:,} order_items to shop.db")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a synthetic e-commerce database")
    parser.add_argument("--rows", type=int, default=1_000_000,
                        help="number of orders to generate (default 1,000,000)")
    args = parser.parse_args()

    n_customers = max(10_000, args.rows // 10)
    generate(n_customers=n_customers, n_orders=args.rows)


if __name__ == "__main__":
    main()
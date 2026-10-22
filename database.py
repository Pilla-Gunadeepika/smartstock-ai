
import sqlite3
from pathlib import Path

# Store the database beside this Python file
DB_PATH = Path(__file__).resolve().parent / "warehouse.db"


def get_connection():
    """Create a connection to the warehouse database."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    """Create the required database tables."""

    with get_connection() as connection:

        # Main inventory table
        connection.execute("""
            CREATE TABLE IF NOT EXISTS products (
                product_id TEXT PRIMARY KEY,
                product TEXT NOT NULL,
                category TEXT NOT NULL,
                warehouse TEXT NOT NULL,
                stock INTEGER NOT NULL DEFAULT 0 CHECK(stock >= 0),
                reorder_level INTEGER NOT NULL DEFAULT 0
                    CHECK(reorder_level >= 0),
                price REAL NOT NULL DEFAULT 0 CHECK(price >= 0),
                expiry_date TEXT,
                serial_number TEXT,
                warranty_end TEXT,
                batch TEXT,
                temperature REAL,
                status TEXT DEFAULT 'Healthy'
            )
        """)

        # Record inventory changes and other actions
        connection.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action_time TEXT NOT NULL,
                username TEXT NOT NULL,
                action TEXT NOT NULL
            )
        """)

        # Record damaged products
        connection.execute("""
            CREATE TABLE IF NOT EXISTS damage_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_date TEXT NOT NULL,
                product_id TEXT NOT NULL,
                quantity INTEGER NOT NULL CHECK(quantity > 0),
                reason TEXT NOT NULL,
                notes TEXT,
                FOREIGN KEY(product_id)
                    REFERENCES products(product_id)
            )
        """)


def get_products():
    """Return all saved products."""
    with get_connection() as connection:
        rows = connection.execute("""
            SELECT * FROM products ORDER BY product ASC
        """).fetchall()

        return [dict(row) for row in rows]


def add_product(product):
    """Insert one product into the database."""
    with get_connection() as connection:
        connection.execute("""
            INSERT INTO products (
                product_id, product, category, warehouse,
                stock, reorder_level, price, expiry_date,
                serial_number, warranty_end, batch,
                temperature, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            product["Product ID"],
            product["Product"],
            product["Category"],
            product["Warehouse"],
            int(product["Stock"]),
            int(product["Reorder Level"]),
            float(product["Price"]),
            str(product["Expiry Date"])
                if product.get("Expiry Date") else None,
            product.get("Serial Number"),
            str(product["Warranty End"])
                if product.get("Warranty End") else None,
            product.get("Batch"),
            product.get("Temperature"),
            product.get("Status", "Healthy")
        ))


def update_stock(product_id, new_stock):
    """Update stock for an existing product."""
    if new_stock < 0:
        raise ValueError("Stock cannot be negative.")

    with get_connection() as connection:
        cursor = connection.execute("""
            UPDATE products
            SET stock = ?,
                status = CASE
                    WHEN ? <= reorder_level THEN 'Low Stock'
                    ELSE 'Healthy'
                END
            WHERE product_id = ?
        """, (int(new_stock), int(new_stock), product_id))

        if cursor.rowcount == 0:
            raise ValueError("Product ID was not found.")


def add_audit_log(username, action):
    """Save an action to the audit table."""
    from datetime import datetime

    with get_connection() as connection:
        connection.execute("""
            INSERT INTO audit_logs (action_time, username, action)
            VALUES (?, ?, ?)
        """, (
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            username,
            action
        ))


def get_audit_logs():
    """Return saved audit history."""
    with get_connection() as connection:
        rows = connection.execute("""
            SELECT action_time AS 'Time',
                   username AS 'User',
                   action AS 'Action'
            FROM audit_logs
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def add_damage_report(product_id, quantity, reason, notes=""):
    """Save a damage report for an existing product."""
    from datetime import date

    if quantity <= 0:
        raise ValueError("Damage quantity must be positive.")

    with get_connection() as connection:
        connection.execute("""
            INSERT INTO damage_reports (
                report_date, product_id, quantity, reason, notes
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            str(date.today()),
            product_id,
            int(quantity),
            reason,
            notes
        ))


def get_damage_reports():
    """Return saved damage reports."""
    with get_connection() as connection:
        rows = connection.execute("""
            SELECT
                d.id AS 'Report ID',
                d.report_date AS 'Date',
                p.product AS 'Product',
                d.quantity AS 'Quantity',
                d.reason AS 'Reason',
                d.notes AS 'Notes'
            FROM damage_reports d
            JOIN products p ON p.product_id = d.product_id
            ORDER BY d.id DESC
        """).fetchall()

        return [dict(row) for row in rows]

def edit_product(product_id, product):
    """Update an existing product's details."""
    with get_connection() as connection:
        cursor = connection.execute("""
            UPDATE products
            SET product = ?,
                category = ?,
                warehouse = ?,
                reorder_level = ?,
                price = ?,
                expiry_date = ?,
                serial_number = ?,
                warranty_end = ?,
                batch = ?,
                temperature = ?
            WHERE product_id = ?
        """, (
            product["Product"],
            product["Category"],
            product["Warehouse"],
            int(product["Reorder Level"]),
            float(product["Price"]),
            str(product["Expiry Date"])
                if product.get("Expiry Date") else None,
            product.get("Serial Number"),
            str(product["Warranty End"])
                if product.get("Warranty End") else None,
            product.get("Batch"),
            product.get("Temperature"),
            product_id
        ))

        if cursor.rowcount == 0:
            raise ValueError("Product ID was not found.")


def delete_product(product_id):
    """Delete a product by its ID."""
    with get_connection() as connection:
        connection.execute(
            "DELETE FROM products WHERE product_id = ?",
            (product_id,)
        )


# Create the database and tables when this module is run directly
if __name__ == "__main__":
    init_db()
    print("Database created successfully!")
    print(f"Database location: {DB_PATH}")




def transfer_stock(source_product_id, destination_product_id, quantity):
    """Transfer stock between warehouses safely."""

    if quantity <= 0:
        raise ValueError("Transfer quantity must be greater than zero.")

    with get_connection() as connection:
        try:
            connection.execute("BEGIN IMMEDIATE")

            source = connection.execute(
                """
                SELECT product_id, product, warehouse, stock, reorder_level
                FROM products
                WHERE product_id = ?
                """,
                (source_product_id,)
            ).fetchone()

            destination = connection.execute(
                """
                SELECT product_id, product, warehouse, stock, reorder_level
                FROM products
                WHERE product_id = ?
                """,
                (destination_product_id,)
            ).fetchone()

            if source is None or destination is None:
                raise ValueError("Source or destination product was not found.")

            if source["product"] != destination["product"]:
                raise ValueError("Both records must be for the same product.")

            if source["warehouse"] == destination["warehouse"]:
                raise ValueError("Source and destination must be different warehouses.")

            transferable_surplus = max(
                0,
                int(source["stock"]) - int(source["reorder_level"])
            )

            if quantity > transferable_surplus:
                raise ValueError(
                    f"Only {transferable_surplus} units can be transferred "
                    "without going below the source reorder level."
                )

            new_source_stock = int(source["stock"]) - quantity
            new_destination_stock = int(destination["stock"]) + quantity

            connection.execute(
                """
                UPDATE products
                SET stock = ?,
                    status = CASE
                        WHEN ? <= reorder_level THEN 'Low Stock'
                        ELSE 'Healthy'
                    END
                WHERE product_id = ?
                """,
                (new_source_stock, new_source_stock, source_product_id)
            )

            connection.execute(
                """
                UPDATE products
                SET stock = ?,
                    status = CASE
                        WHEN ? <= reorder_level THEN 'Low Stock'
                        ELSE 'Healthy'
                    END
                WHERE product_id = ?
                """,
                (
                    new_destination_stock,
                    new_destination_stock,
                    destination_product_id
                )
            )

        except Exception:
            connection.rollback()
            raise
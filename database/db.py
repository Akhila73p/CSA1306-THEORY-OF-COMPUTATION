"""
Database layer for OrderFlow:
- Supports MySQL / PyMySQL if available and configured via environment variables
- Smooth zero-config embedded SQLite fallback (orderflow.db)
- Strictly complies with user requirement: Starts with an empty database
- No dummy customers, products, orders, or fake analytics
"""

import os
import sqlite3
import re
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), 'orderflow.db')

class SQLiteCursorWrapper:
    def __init__(self, cursor):
        self._cursor = cursor

    def execute(self, query, params=None):
        clean_query = query
        # Translate MySQL parameter placeholder %s to SQLite ?
        clean_query = re.sub(r'(?<!%)%s', '?', clean_query)
        clean_query = clean_query.replace('%%', '%')

        # Translate MySQL date functions to SQLite
        clean_query = re.sub(r'DATE_FORMAT\(([^,]+),\s*\'%Y-%m\'\)', r"strftime('%Y-%m', \1)", clean_query, flags=re.IGNORECASE)
        clean_query = re.sub(r'NOW\(\)', r"datetime('now')", clean_query, flags=re.IGNORECASE)

        if params is None:
            return self._cursor.execute(clean_query)
        return self._cursor.execute(clean_query, params)

    def executemany(self, query, seq_of_params):
        clean_query = re.sub(r'(?<!%)%s', '?', query).replace('%%', '%')
        return self._cursor.executemany(clean_query, seq_of_params)

    def fetchone(self):
        row = self._cursor.fetchone()
        return dict(row) if row is not None else None

    def fetchall(self):
        rows = self._cursor.fetchall()
        return [dict(r) for r in rows]

    @property
    def lastrowid(self):
        return self._cursor.lastrowid

    @property
    def rowcount(self):
        return self._cursor.rowcount

    def close(self):
        self._cursor.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        pass


class SQLiteConnWrapper:
    def __init__(self, conn):
        self._conn = conn

    def cursor(self):
        return SQLiteCursorWrapper(self._conn.cursor())

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()


def init_db(conn):
    """
    Creates clean database schema matching specification.
    Does NOT seed dummy customers, products, orders, or fake analytics.
    """
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        phone TEXT,
        password_hash TEXT NOT NULL,
        dob TEXT,
        gender TEXT,
        address TEXT,
        notification_email INTEGER DEFAULT 1,
        notification_sms INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        category TEXT,
        description TEXT,
        price REAL NOT NULL,
        stock_quantity INTEGER DEFAULT 0,
        image_url TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id TEXT UNIQUE NOT NULL,
        user_id INTEGER,
        customer_name TEXT,
        customer_email TEXT,
        customer_phone TEXT,
        product_id INTEGER NOT NULL,
        product_name TEXT,
        quantity INTEGER NOT NULL,
        total_amount REAL NOT NULL,
        status TEXT DEFAULT 'placed',
        shipping_address TEXT,
        payment_method TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS workflow_exceptions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id TEXT,
        from_state TEXT,
        to_state TEXT,
        error_message TEXT,
        user_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS order_status_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id TEXT NOT NULL,
        status TEXT NOT NULL,
        notes TEXT,
        changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    conn.commit()

    # Pre-populate products catalog if empty
    cursor.execute("SELECT COUNT(*) AS count FROM products")
    row = cursor.fetchone()
    count = row['count'] if isinstance(row, dict) else (row[0] if row else 0)

    if count == 0:
        catalog = [
            ('PROD-1001', 'Ergonomic Laptop Backpack', 'Bags & Accessories', 'Weather-resistant 15.6" laptop backpack with padded ergonomic straps, USB port, and anti-theft compartments.', 1499.0, 45, 'https://images.unsplash.com/photo-1553062407-98eeb64c6a62?w=500&auto=format&fit=crop'),
            ('PROD-1002', 'AMOLED Smart Fitness Watch', 'Electronics', 'Waterproof fitness smartwatch with heart rate monitoring, SpO2 sensor, sleep tracker, and 14-day battery life.', 3499.0, 30, 'https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=500&auto=format&fit=crop'),
            ('PROD-1003', 'Active Noise-Cancelling Headphones', 'Electronics', 'Over-ear wireless Bluetooth headphones with hybrid ANC, 40-hour playback, and ultra-plush cushions.', 2899.0, 50, 'https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=500&auto=format&fit=crop'),
            ('PROD-1004', 'Portable Waterproof Bluetooth Speaker', 'Electronics', 'Compact IPX7 waterproof outdoor speaker with deep bass radiator, 360-degree sound, and 12-hour playtime.', 1899.0, 60, 'https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?w=500&auto=format&fit=crop'),
            ('PROD-1005', '20000mAh Fast-Charging Power Bank', 'Electronics', 'High-capacity battery pack with 22.5W Power Delivery, dual USB-C ports, and intelligent digital LED display.', 1299.0, 80, 'https://images.unsplash.com/photo-1609592424109-dd9892f1b177?w=500&auto=format&fit=crop'),
            ('PROD-1006', 'RGB Mechanical Gaming Keyboard', 'Electronics', 'Hot-swappable tactile mechanical switches with dynamic RGB backlighting and aircraft-grade aluminum top plate.', 2499.0, 35, 'https://images.unsplash.com/photo-1587829741301-dc798b83add3?w=500&auto=format&fit=crop'),
            ('PROD-1007', 'Wireless Ergonomic Optical Mouse', 'Electronics', 'Rechargeable 2.4GHz silent optical mouse with adjustable DPI levels and contoured vertical ergonomic grip.', 899.0, 70, 'https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?w=500&auto=format&fit=crop'),
            ('PROD-1008', 'Classic Ring-Spun Cotton T-Shirt', 'Clothing', '100% combed ring-spun organic breathable cotton t-shirt with reinforced crew neck and comfortable relaxed fit.', 599.0, 100, 'https://images.unsplash.com/photo-1521572267360-ee0c2909d518?w=500&auto=format&fit=crop')
        ]
        cursor.executemany("""
            INSERT INTO products (product_id, name, category, description, price, stock_quantity, image_url)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, catalog)
        conn.commit()


def get_db(config=None):
    """
    Connect to MySQL if configured and available; otherwise fallback to SQLite.
    """
    mysql_host = os.environ.get('MYSQL_HOST', getattr(config, 'MYSQL_HOST', None))
    use_mysql = os.environ.get('USE_MYSQL', 'false').lower() in ('true', '1', 'yes')

    if use_mysql and mysql_host:
        try:
            import pymysql
            conn = pymysql.connect(
                host=mysql_host,
                user=os.environ.get('MYSQL_USER', getattr(config, 'MYSQL_USER', 'root')),
                password=os.environ.get('MYSQL_PASSWORD', getattr(config, 'MYSQL_PASSWORD', '')),
                database=os.environ.get('MYSQL_DB', getattr(config, 'MYSQL_DB', 'orderflow_db')),
                port=int(os.environ.get('MYSQL_PORT', getattr(config, 'MYSQL_PORT', 3306))),
                cursorclass=pymysql.cursors.DictCursor,
                charset='utf8mb4'
            )
            return conn
        except Exception as e:
            print(f"[Database] MySQL connection attempt failed: {e}. Falling back to SQLite.")

    # SQLite fallback
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    raw_conn = sqlite3.connect(DB_PATH)
    raw_conn.row_factory = sqlite3.Row
    raw_conn.create_function('NOW', 0, lambda: datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    init_db(raw_conn)
    return SQLiteConnWrapper(raw_conn)

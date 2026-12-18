"""Koneksi SQLite, skema tabel, dan data awal POS SEMBAKO."""
import os
import sqlite3
import sys
from contextlib import contextmanager


def app_dir():
    """Folder aplikasi (mendukung mode .exe hasil PyInstaller)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


BASE_DIR = app_dir()
DB_DIR = os.path.join(BASE_DIR, "database")
DB_PATH = os.path.join(DB_DIR, "pos_sembako.db")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
RECEIPT_DIR = os.path.join(BASE_DIR, "receipts")
REPORT_DIR = os.path.join(BASE_DIR, "reports")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    full_name     TEXT NOT NULL,
    role          TEXT NOT NULL DEFAULT 'kasir' CHECK (role IN ('admin', 'kasir'))
);

CREATE TABLE IF NOT EXISTS categories (
    category_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    category_name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS products (
    product_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    product_code  TEXT NOT NULL UNIQUE,
    product_name  TEXT NOT NULL,
    category_id   INTEGER NOT NULL REFERENCES categories(category_id),
    unit          TEXT NOT NULL,
    selling_price INTEGER NOT NULL CHECK (selling_price > 0),
    stock         REAL NOT NULL DEFAULT 0 CHECK (stock >= 0),
    minimum_stock REAL NOT NULL DEFAULT 0 CHECK (minimum_stock >= 0)
);

CREATE TABLE IF NOT EXISTS sales (
    sale_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_number   TEXT NOT NULL UNIQUE,
    user_id          INTEGER NOT NULL REFERENCES users(user_id),
    transaction_date TEXT NOT NULL,
    total_amount     INTEGER NOT NULL,
    cash_amount      INTEGER NOT NULL,
    change_amount    INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS sale_items (
    item_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_id      INTEGER NOT NULL REFERENCES sales(sale_id) ON DELETE CASCADE,
    product_id   INTEGER REFERENCES products(product_id) ON DELETE SET NULL,
    product_name TEXT NOT NULL,
    quantity     REAL NOT NULL CHECK (quantity > 0),
    unit_price   INTEGER NOT NULL,
    subtotal     INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS store_settings (
    setting_id    INTEGER PRIMARY KEY CHECK (setting_id = 1),
    store_name    TEXT NOT NULL,
    store_address TEXT NOT NULL DEFAULT '',
    store_phone   TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(transaction_date);
CREATE INDEX IF NOT EXISTS idx_items_sale ON sale_items(sale_id);
CREATE INDEX IF NOT EXISTS idx_products_category ON products(category_id);
"""

CATEGORIES = [
    "Beras dan Bahan Pokok",
    "Minyak dan Bumbu",
    "Makanan Instan",
    "Minuman",
    "Makanan Ringan",
    "Perlengkapan Rumah Tangga",
]

# (kode, nama, indeks kategori (1-6), satuan, harga jual, stok awal, stok minimum)
PRODUCTS = [
    # 1. Beras dan Bahan Pokok (10)
    ("BP-001", "Beras Premium 5 kg", 1, "pak", 72000, 40, 10),
    ("BP-002", "Beras Medium 5 kg", 1, "pak", 64000, 35, 10),
    ("BP-003", "Beras Pulen (curah)", 1, "kg", 14000, 120, 30),
    ("BP-004", "Gula Pasir", 1, "kg", 17500, 80, 20),
    ("BP-005", "Tepung Terigu 1 kg", 1, "pak", 12500, 45, 10),
    ("BP-006", "Tepung Beras 500 g", 1, "pak", 8500, 30, 8),
    ("BP-007", "Telur Ayam", 1, "kg", 29000, 50, 15),
    ("BP-008", "Garam Dapur 250 g", 1, "pcs", 3500, 60, 15),
    ("BP-009", "Kacang Hijau 500 g", 1, "pak", 13000, 25, 8),
    ("BP-010", "Kacang Tanah 500 g", 1, "pak", 16000, 20, 8),
    # 2. Minyak dan Bumbu (9)
    ("MB-001", "Minyak Goreng 1 L", 2, "pcs", 18500, 70, 20),
    ("MB-002", "Minyak Goreng 2 L", 2, "pcs", 36000, 40, 10),
    ("MB-003", "Kecap Manis 135 ml", 2, "botol", 8500, 36, 10),
    ("MB-004", "Saus Sambal 135 ml", 2, "botol", 7500, 30, 10),
    ("MB-005", "Penyedap Rasa 100 g", 2, "pcs", 6500, 48, 12),
    ("MB-006", "Bumbu Nasi Goreng", 2, "sachet", 2500, 100, 25),
    ("MB-007", "Santan Instan 65 ml", 2, "sachet", 3500, 60, 15),
    ("MB-008", "Lada Bubuk 50 g", 2, "pcs", 5500, 25, 8),
    ("MB-009", "Cuka Dapur 100 ml", 2, "botol", 4500, 5, 6),
    # 3. Makanan Instan (9)
    ("MI-001", "Mi Instan Goreng", 3, "bungkus", 3500, 200, 40),
    ("MI-002", "Mi Instan Kuah Soto", 3, "bungkus", 3200, 150, 40),
    ("MI-003", "Mi Instan Kuah Ayam Bawang", 3, "bungkus", 3200, 150, 40),
    ("MI-004", "Mi Instan Kuah Kari Ayam", 3, "bungkus", 3300, 120, 30),
    ("MI-005", "Bihun Jagung Instan", 3, "bungkus", 4000, 60, 15),
    ("MI-006", "Sarden Saus Tomat 155 g", 3, "kaleng", 11500, 40, 10),
    ("MI-007", "Kornet Sapi 198 g", 3, "kaleng", 24000, 7, 8),
    ("MI-008", "Bubur Ayam Instan", 3, "sachet", 5000, 45, 12),
    ("MI-009", "Mi Instan Cup", 3, "cup", 6500, 50, 15),
    # 4. Minuman (8)
    ("MN-001", "Air Mineral 600 ml", 4, "botol", 3500, 120, 30),
    ("MN-002", "Air Mineral Galon 19 L", 4, "galon", 20000, 20, 5),
    ("MN-003", "Teh Celup isi 25", 4, "kotak", 7500, 40, 10),
    ("MN-004", "Kopi Bubuk 200 g", 4, "pak", 14500, 30, 8),
    ("MN-005", "Susu Kental Manis 370 g", 4, "kaleng", 13500, 36, 10),
    ("MN-006", "Susu UHT 1 L", 4, "kotak", 18500, 30, 10),
    ("MN-007", "Sirup 450 ml", 4, "botol", 15500, 5, 6),
    ("MN-008", "Teh Kemasan 350 ml", 4, "botol", 4500, 72, 20),
    # 5. Makanan Ringan (8)
    ("MR-001", "Keripik Kentang 68 g", 5, "bungkus", 10500, 40, 10),
    ("MR-002", "Keripik Singkong 150 g", 5, "bungkus", 9000, 35, 10),
    ("MR-003", "Biskuit Marie 120 g", 5, "bungkus", 7500, 40, 10),
    ("MR-004", "Wafer Cokelat", 5, "bungkus", 7000, 45, 12),
    ("MR-005", "Kacang Garing 200 g", 5, "bungkus", 8500, 30, 8),
    ("MR-006", "Permen Mint", 5, "bungkus", 5000, 50, 12),
    ("MR-007", "Biskuit Krekers 200 g", 5, "bungkus", 9500, 32, 10),
    ("MR-008", "Kerupuk Udang 250 g", 5, "bungkus", 12500, 28, 8),
    # 6. Perlengkapan Rumah Tangga (8)
    ("RT-001", "Sabun Cuci Piring 400 ml", 6, "pcs", 8500, 40, 10),
    ("RT-002", "Detergen Bubuk 800 g", 6, "pcs", 19500, 35, 10),
    ("RT-003", "Pewangi Pakaian 900 ml", 6, "pcs", 14500, 25, 8),
    ("RT-004", "Sabun Mandi Batang", 6, "pcs", 3500, 90, 20),
    ("RT-005", "Pasta Gigi 120 g", 6, "pcs", 11500, 40, 10),
    ("RT-006", "Tisu Gulung", 6, "roll", 4500, 50, 15),
    ("RT-007", "Pembersih Lantai 800 ml", 6, "pcs", 12500, 6, 8),
    ("RT-008", "Obat Nyamuk Bakar", 6, "dus", 6500, 30, 10),
]

DEFAULT_STORE = ("Toko Sembako Berkah", "Jl. Merdeka No. 10", "0812-3456-7890")


def get_connection():
    """Buka koneksi baru. Transaksi dikelola manual (isolation_level=None)."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db_connection(write=False):
    """Context manager koneksi.

    write=True membuka transaksi (BEGIN IMMEDIATE); otomatis COMMIT bila sukses
    dan ROLLBACK bila terjadi error, sehingga data selalu konsisten.
    """
    conn = get_connection()
    try:
        if write:
            conn.execute("BEGIN IMMEDIATE")
        yield conn
        if write:
            conn.execute("COMMIT")
    except Exception:
        if write and conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def init_db():
    """Buat tabel (jika belum ada) dan isi data awal pada pemakaian pertama."""
    conn = get_connection()
    try:
        conn.executescript(SCHEMA)
        conn.execute("BEGIN IMMEDIATE")
        try:
            _seed(conn)
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise
    finally:
        conn.close()


def _seed(conn):
    conn.execute(
        "INSERT OR IGNORE INTO store_settings (setting_id, store_name, store_address, store_phone) "
        "VALUES (1, ?, ?, ?)",
        DEFAULT_STORE,
    )
    if conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO categories (category_name) VALUES (?)", [(c,) for c in CATEGORIES]
        )
        ids = {
            row["category_name"]: row["category_id"]
            for row in conn.execute("SELECT category_id, category_name FROM categories")
        }
        conn.executemany(
            "INSERT INTO products (product_code, product_name, category_id, unit, "
            "selling_price, stock, minimum_stock) VALUES (?, ?, ?, ?, ?, ?, ?)",
            [
                (code, name, ids[CATEGORIES[cat - 1]], unit, price, stock, min_stock)
                for code, name, cat, unit, price, stock, min_stock in PRODUCTS
            ],
        )

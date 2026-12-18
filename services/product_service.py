"""Pengelolaan data produk dan kategori."""
import sqlite3

from database import db_connection
from utils import parse_money, parse_qty


class ProductError(Exception):
    """Kesalahan validasi produk yang aman ditampilkan ke pengguna."""


_BASE_SELECT = (
    "SELECT p.*, c.category_name FROM products p "
    "JOIN categories c ON c.category_id = p.category_id"
)


def list_categories():
    with db_connection() as conn:
        rows = conn.execute("SELECT category_id, category_name FROM categories ORDER BY category_id").fetchall()
    return [dict(r) for r in rows]


def list_products(search="", category_id=None):
    sql = _BASE_SELECT + " WHERE 1=1"
    params = []
    if search:
        sql += " AND (p.product_code LIKE ? OR p.product_name LIKE ?)"
        params += [f"%{search}%", f"%{search}%"]
    if category_id:
        sql += " AND p.category_id = ?"
        params.append(category_id)
    sql += " ORDER BY p.category_id, p.product_code"
    with db_connection() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def get_product(product_id):
    with db_connection() as conn:
        row = conn.execute(_BASE_SELECT + " WHERE p.product_id = ?", (product_id,)).fetchone()
    return dict(row) if row else None


def _clean(data):
    code = str(data.get("product_code", "")).strip().upper()
    name = str(data.get("product_name", "")).strip()
    unit = str(data.get("unit", "")).strip()
    if not code:
        raise ProductError("Kode produk wajib diisi.")
    if len(code) > 20 or " " in code:
        raise ProductError("Kode produk maksimal 20 karakter dan tanpa spasi.")
    if not name:
        raise ProductError("Nama produk wajib diisi.")
    if not data.get("category_id"):
        raise ProductError("Kategori wajib dipilih.")
    if not unit:
        raise ProductError("Satuan wajib diisi.")
    try:
        price = parse_money(data.get("selling_price"))
    except ValueError:
        raise ProductError("Harga jual harus berupa angka.") from None
    if price <= 0:
        raise ProductError("Harga jual harus lebih dari nol.")
    try:
        stock = parse_qty(data.get("stock"))
        minimum = parse_qty(data.get("minimum_stock"))
    except ValueError:
        raise ProductError("Stok dan batas minimum stok harus berupa angka.") from None
    if stock < 0 or minimum < 0:
        raise ProductError("Stok dan batas minimum stok tidak boleh negatif.")
    return {
        "product_code": code,
        "product_name": name,
        "category_id": int(data["category_id"]),
        "unit": unit,
        "selling_price": price,
        "stock": stock,
        "minimum_stock": minimum,
    }


def add_product(data):
    item = _clean(data)
    try:
        with db_connection(write=True) as conn:
            cur = conn.execute(
                "INSERT INTO products (product_code, product_name, category_id, unit, "
                "selling_price, stock, minimum_stock) VALUES (:product_code, :product_name, "
                ":category_id, :unit, :selling_price, :stock, :minimum_stock)",
                item,
            )
            return cur.lastrowid
    except sqlite3.IntegrityError:
        raise ProductError(f"Kode produk '{item['product_code']}' sudah digunakan.") from None


def update_product(product_id, data):
    item = _clean(data)
    item["product_id"] = product_id
    try:
        with db_connection(write=True) as conn:
            cur = conn.execute(
                "UPDATE products SET product_code=:product_code, product_name=:product_name, "
                "category_id=:category_id, unit=:unit, selling_price=:selling_price, "
                "stock=:stock, minimum_stock=:minimum_stock WHERE product_id=:product_id",
                item,
            )
            if cur.rowcount == 0:
                raise ProductError("Produk tidak ditemukan.")
    except sqlite3.IntegrityError:
        raise ProductError(f"Kode produk '{item['product_code']}' sudah digunakan.") from None


def delete_product(product_id):
    """Hapus produk. Riwayat transaksi tetap utuh karena memakai snapshot nama/harga."""
    with db_connection(write=True) as conn:
        cur = conn.execute("DELETE FROM products WHERE product_id = ?", (product_id,))
        if cur.rowcount == 0:
            raise ProductError("Produk tidak ditemukan.")


def count_products():
    with db_connection() as conn:
        return conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]


def count_categories():
    with db_connection() as conn:
        return conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]


def low_stock_products():
    """Produk dengan stok <= batas minimum, yang paling kritis lebih dulu."""
    sql = (
        _BASE_SELECT
        + " WHERE p.stock <= p.minimum_stock ORDER BY (p.stock - p.minimum_stock), p.product_name"
    )
    with db_connection() as conn:
        return [dict(r) for r in conn.execute(sql).fetchall()]

"""Transaksi penjualan: checkout atomik, riwayat, ringkasan dashboard, dan data laporan."""
from datetime import date, datetime, timedelta

from database import db_connection
from utils import format_qty, format_rupiah

EPS = 1e-6


class TransactionError(Exception):
    """Kesalahan transaksi yang aman ditampilkan ke pengguna."""


def _next_day(date_str):
    return (datetime.strptime(date_str, "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")


def _next_invoice(conn, now):
    prefix = f"INV-{now:%Y%m%d}-"
    row = conn.execute(
        "SELECT invoice_number FROM sales WHERE invoice_number LIKE ? "
        "ORDER BY invoice_number DESC LIMIT 1",
        (prefix + "%",),
    ).fetchone()
    seq = 1
    if row:
        try:
            seq = int(row["invoice_number"].rsplit("-", 1)[1]) + 1
        except ValueError:
            seq = 1
    return f"{prefix}{seq:04d}"


def checkout(user_id, items, cash_amount):
    """Simpan transaksi, rincian barang, dan kurangi stok dalam SATU transaksi database.

    items: list dict {"product_id": int, "quantity": float}.
    Jika ada satu validasi yang gagal, seluruh perubahan dibatalkan (rollback)
    sehingga stok tidak berkurang dan tidak ada transaksi setengah jadi.
    """
    if not items:
        raise TransactionError("Keranjang masih kosong.")

    merged = {}
    for item in items:
        qty = float(item["quantity"])
        if qty <= 0:
            raise TransactionError("Jumlah pembelian harus lebih dari nol.")
        pid = item["product_id"]
        merged[pid] = round(merged.get(pid, 0) + qty, 3)

    now = datetime.now()
    with db_connection(write=True) as conn:
        lines = []
        total = 0
        for pid, qty in merged.items():
            p = conn.execute(
                "SELECT product_name, selling_price, stock FROM products WHERE product_id = ?",
                (pid,),
            ).fetchone()
            if p is None:
                raise TransactionError("Ada produk di keranjang yang sudah tidak tersedia.")
            if qty > p["stock"] + EPS:
                raise TransactionError(
                    f"Stok '{p['product_name']}' tidak mencukupi "
                    f"(tersedia {format_qty(p['stock'])}, diminta {format_qty(qty)})."
                )
            subtotal = int(round(p["selling_price"] * qty))
            lines.append((pid, p["product_name"], qty, p["selling_price"], subtotal))
            total += subtotal

        if cash_amount < total:
            raise TransactionError(f"Pembayaran kurang {format_rupiah(total - cash_amount)}.")

        invoice = _next_invoice(conn, now)
        change = cash_amount - total
        cur = conn.execute(
            "INSERT INTO sales (invoice_number, user_id, transaction_date, total_amount, "
            "cash_amount, change_amount) VALUES (?, ?, ?, ?, ?, ?)",
            (invoice, user_id, now.strftime("%Y-%m-%d %H:%M:%S"), total, cash_amount, change),
        )
        sale_id = cur.lastrowid
        for pid, name, qty, price, subtotal in lines:
            conn.execute(
                "INSERT INTO sale_items (sale_id, product_id, product_name, quantity, "
                "unit_price, subtotal) VALUES (?, ?, ?, ?, ?, ?)",
                (sale_id, pid, name, qty, price, subtotal),
            )
            upd = conn.execute(
                "UPDATE products SET stock = ROUND(stock - ?, 3) "
                "WHERE product_id = ? AND stock >= ? - ?",
                (qty, pid, qty, EPS),
            )
            if upd.rowcount != 1:
                raise TransactionError(f"Stok '{name}' berubah saat diproses. Coba ulangi transaksi.")

    return {"sale_id": sale_id, "invoice_number": invoice, "total": total, "change": change}


def _filters(search="", date_from=None, date_to=None):
    where, params = "WHERE 1=1", []
    if search:
        where += " AND s.invoice_number LIKE ?"
        params.append(f"%{search}%")
    if date_from:
        where += " AND s.transaction_date >= ?"
        params.append(date_from)
    if date_to:
        where += " AND s.transaction_date < ?"
        params.append(_next_day(date_to))
    return where, params


def list_sales(search="", date_from=None, date_to=None, limit=2000):
    where, params = _filters(search, date_from, date_to)
    sql = (
        "SELECT s.*, u.full_name AS cashier, "
        "(SELECT COUNT(*) FROM sale_items i WHERE i.sale_id = s.sale_id) AS item_count "
        "FROM sales s JOIN users u ON u.user_id = s.user_id " + where +
        " ORDER BY s.transaction_date DESC, s.sale_id DESC LIMIT ?"
    )
    with db_connection() as conn:
        return [dict(r) for r in conn.execute(sql, params + [limit]).fetchall()]


def sales_summary(search="", date_from=None, date_to=None):
    where, params = _filters(search, date_from, date_to)
    with db_connection() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS cnt, COALESCE(SUM(s.total_amount), 0) AS total FROM sales s " + where,
            params,
        ).fetchone()
    return {"count": row["cnt"], "total": row["total"]}


def get_sale(sale_id):
    with db_connection() as conn:
        sale = conn.execute(
            "SELECT s.*, u.full_name AS cashier FROM sales s "
            "JOIN users u ON u.user_id = s.user_id WHERE s.sale_id = ?",
            (sale_id,),
        ).fetchone()
        if sale is None:
            return None
        items = conn.execute(
            "SELECT * FROM sale_items WHERE sale_id = ? ORDER BY item_id", (sale_id,)
        ).fetchall()
    result = dict(sale)
    result["items"] = [dict(i) for i in items]
    return result


def today_summary():
    today = date.today().strftime("%Y-%m-%d")
    return sales_summary(date_from=today, date_to=today)


def recent_sales(limit=8):
    return list_sales(limit=limit)


def sales_last_days(days=7):
    """Omzet harian untuk `days` hari terakhir (hari tanpa transaksi bernilai 0)."""
    end = date.today()
    start = end - timedelta(days=days - 1)
    with db_connection() as conn:
        rows = conn.execute(
            "SELECT substr(transaction_date, 1, 10) AS d, SUM(total_amount) AS t FROM sales "
            "WHERE transaction_date >= ? AND transaction_date < ? GROUP BY d",
            (start.isoformat(), (end + timedelta(days=1)).isoformat()),
        ).fetchall()
    totals = {r["d"]: r["t"] for r in rows}
    return [
        (start + timedelta(days=i), totals.get((start + timedelta(days=i)).isoformat(), 0))
        for i in range(days)
    ]


def report_data(start_date, end_date, group):
    """Data laporan untuk rentang tanggal (YYYY-MM-DD, inklusif).

    group: 'transaction' (per transaksi), 'day' (per hari), atau 'month' (per bulan).
    """
    lo, hi = start_date, _next_day(end_date)
    with db_connection() as conn:
        summary = conn.execute(
            "SELECT COUNT(*) AS cnt, COALESCE(SUM(total_amount), 0) AS total FROM sales "
            "WHERE transaction_date >= ? AND transaction_date < ?",
            (lo, hi),
        ).fetchone()
        if group == "transaction":
            rows = conn.execute(
                "SELECT s.invoice_number AS key, s.transaction_date AS at, u.full_name AS cashier, "
                "1 AS cnt, s.total_amount AS total FROM sales s JOIN users u ON u.user_id = s.user_id "
                "WHERE s.transaction_date >= ? AND s.transaction_date < ? "
                "ORDER BY s.transaction_date, s.sale_id",
                (lo, hi),
            ).fetchall()
        else:
            width = 10 if group == "day" else 7
            rows = conn.execute(
                f"SELECT substr(transaction_date, 1, {width}) AS key, COUNT(*) AS cnt, "
                "SUM(total_amount) AS total FROM sales "
                "WHERE transaction_date >= ? AND transaction_date < ? GROUP BY key ORDER BY key",
                (lo, hi),
            ).fetchall()
    return {"count": summary["cnt"], "total": summary["total"], "rows": [dict(r) for r in rows]}

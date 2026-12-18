"""Pembuatan struk belanja: teks, PDF (ReportLab), dan cetak melalui Windows."""
import os
import subprocess
import sys
import textwrap
from datetime import datetime

from database import RECEIPT_DIR
from services import settings_service, transaction_service
from utils import format_number, format_qty, format_rupiah

RECEIPT_WIDTH = 40


class ReceiptError(Exception):
    """Kesalahan pembuatan/pencetakan struk."""


def get_receipt_data(sale_id):
    sale = transaction_service.get_sale(sale_id)
    if sale is None:
        raise ReceiptError("Transaksi tidak ditemukan.")
    return {"store": settings_service.get_store(), "sale": sale}


def _center(text):
    return text.center(RECEIPT_WIDTH).rstrip()


def _wrap(text):
    return textwrap.wrap(text, RECEIPT_WIDTH) or [""]


def _lr(left, right):
    space = RECEIPT_WIDTH - len(left) - len(right)
    if space < 1:
        left = left[: max(0, RECEIPT_WIDTH - len(right) - 1)]
        space = 1
    return left + " " * space + right


def build_receipt_lines(data):
    store, sale = data["store"], data["sale"]
    w = RECEIPT_WIDTH
    lines = [_center(t) for t in _wrap(store["store_name"].upper())]
    if store["store_address"]:
        lines += [_center(t) for t in _wrap(store["store_address"])]
    if store["store_phone"]:
        lines.append(_center(f"Telp: {store['store_phone']}"))
    lines.append("=" * w)
    when = datetime.strptime(sale["transaction_date"], "%Y-%m-%d %H:%M:%S")
    lines.append(_lr("No. Transaksi", sale["invoice_number"]))
    lines.append(_lr("Tanggal", when.strftime("%d/%m/%Y %H:%M")))
    lines.append(_lr("Kasir", sale["cashier"][:24]))
    lines.append("-" * w)
    for item in sale["items"]:
        lines += _wrap(item["product_name"])
        left = f"  {format_qty(item['quantity'])} x {format_number(item['unit_price'])}"
        lines.append(_lr(left, format_number(item["subtotal"])))
    lines.append("-" * w)
    lines.append(_lr("TOTAL", format_rupiah(sale["total_amount"])))
    lines.append(_lr("TUNAI", format_rupiah(sale["cash_amount"])))
    lines.append(_lr("KEMBALI", format_rupiah(sale["change_amount"])))
    lines.append("=" * w)
    lines.append(_center("Terima kasih"))
    lines.append(_center("Selamat berbelanja kembali"))
    return lines


def build_receipt_text(data):
    return "\n".join(build_receipt_lines(data))


def default_pdf_path(invoice_number):
    os.makedirs(RECEIPT_DIR, exist_ok=True)
    return os.path.join(RECEIPT_DIR, f"{invoice_number}.pdf")


def save_receipt_pdf(sale_id, path=None):
    """Simpan struk sebagai PDF berukuran kertas thermal 80 mm. Mengembalikan path file."""
    try:
        from reportlab.lib.units import mm
        from reportlab.pdfgen import canvas
    except ImportError:
        raise ReceiptError("Pustaka ReportLab belum terpasang. Jalankan: pip install reportlab") from None

    data = get_receipt_data(sale_id)
    path = path or default_pdf_path(data["sale"]["invoice_number"])
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)

    lines = build_receipt_lines(data)
    font, size, leading, margin = "Courier", 8, 10.5, 5 * mm
    width = 80 * mm
    height = len(lines) * leading + 2 * margin
    pdf = canvas.Canvas(path, pagesize=(width, height))
    pdf.setTitle(f"Struk {data['sale']['invoice_number']}")
    pdf.setFont(font, size)
    y = height - margin - size
    for line in lines:
        safe = line.encode("cp1252", "replace").decode("cp1252")
        pdf.drawString(margin, y, safe)
        y -= leading
    pdf.save()
    return path


def print_receipt(sale_id):
    """Cetak struk lewat fasilitas pencetakan Windows.

    Mengembalikan (path_pdf, berhasil_dikirim_ke_printer). Di sistem non-Windows
    file PDF hanya dibuka dengan aplikasi bawaan agar bisa dicetak manual.
    """
    path = save_receipt_pdf(sale_id)
    try:
        if sys.platform.startswith("win"):
            os.startfile(path, "print")  # noqa: S606 - hanya Windows
            return path, True
        opener = "open" if sys.platform == "darwin" else "xdg-open"
        subprocess.Popen([opener, path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass
    return path, False

"""Fungsi bantu umum (tanpa ketergantungan pada GUI)."""
import re
from datetime import datetime

DAY_NAMES = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
DAY_SHORT = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
MONTH_NAMES = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
]


def format_number(value):
    """12500 -> '12.500'."""
    return f"{int(round(value)):,}".replace(",", ".")


def format_rupiah(value):
    """12500 -> 'Rp 12.500'."""
    return "Rp " + format_number(value)


def short_rupiah(value):
    """Format ringkas untuk label grafik: 1250000 -> '1,3jt', 45000 -> '45rb'."""
    value = float(value)
    if value >= 1_000_000:
        return f"{value / 1_000_000:.1f}jt".replace(".", ",")
    if value >= 1_000:
        return f"{value / 1_000:.0f}rb"
    return str(int(value))


def format_qty(value):
    """2.5 -> '2,5'; 3.0 -> '3'."""
    text = f"{float(value):.3f}".rstrip("0").rstrip(".")
    return (text or "0").replace(".", ",")


def parse_money(text):
    """Ambil angka bulat dari teks ('Rp 50.000' -> 50000)."""
    digits = re.sub(r"\D", "", str(text or ""))
    if not digits:
        raise ValueError("Nominal tidak valid")
    return int(digits)


def parse_qty(text):
    """Ubah teks jumlah (boleh desimal dengan koma/titik) menjadi float."""
    cleaned = str(text or "").strip().replace(",", ".")
    try:
        value = float(cleaned)
    except ValueError:
        raise ValueError("Jumlah tidak valid") from None
    if value != value or value in (float("inf"), float("-inf")):
        raise ValueError("Jumlah tidak valid")
    return round(value, 3)


def parse_date(text):
    """Terima 'YYYY-MM-DD', 'DD/MM/YYYY' atau 'DD-MM-YYYY'."""
    cleaned = str(text or "").strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue
    raise ValueError("Format tanggal tidak valid. Gunakan YYYY-MM-DD, contoh: 2026-12-11.")


def format_datetime(text, with_seconds=True):
    """'2026-12-11 14:30:05' -> '11/12/2026 14:30:05'."""
    try:
        dt = datetime.strptime(text, "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return str(text)
    return dt.strftime("%d/%m/%Y %H:%M:%S" if with_seconds else "%d/%m/%Y %H:%M")


def format_date_id(d):
    """date -> 'Jumat, 11/12/2026'."""
    return f"{DAY_NAMES[d.weekday()]}, {d:%d/%m/%Y}"

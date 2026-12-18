"""Laporan penjualan: penentuan periode, pengolahan data, dan ekspor PDF."""
import calendar
import os
from datetime import date, datetime
from xml.sax.saxutils import escape

from services import settings_service, transaction_service
from utils import MONTH_NAMES, format_date_id, format_datetime, format_number, format_rupiah, parse_date

MODES = ["Harian", "Bulanan", "Tahunan", "Rentang Tanggal"]


class ReportError(Exception):
    """Kesalahan input/pembuatan laporan."""


def _year(value):
    try:
        year = int(str(value).strip())
    except ValueError:
        raise ReportError("Tahun harus berupa angka, contoh: 2026.") from None
    if not 2000 <= year <= 2100:
        raise ReportError("Tahun harus berada di antara 2000 dan 2100.")
    return year


def resolve_period(mode, day=None, month=None, year=None, start=None, end=None):
    """Ubah pilihan pengguna menjadi periode laporan (start, end, judul, pengelompokan)."""
    try:
        if mode == "Harian":
            d = parse_date(day)
            return {"start": d, "end": d, "group": "transaction",
                    "title": "Laporan Harian", "period_label": format_date_id(d)}
        if mode == "Bulanan":
            y, m = _year(year), int(month)
            last = calendar.monthrange(y, m)[1]
            return {"start": date(y, m, 1), "end": date(y, m, last), "group": "day",
                    "title": "Laporan Bulanan", "period_label": f"{MONTH_NAMES[m - 1]} {y}"}
        if mode == "Tahunan":
            y = _year(year)
            return {"start": date(y, 1, 1), "end": date(y, 12, 31), "group": "month",
                    "title": "Laporan Tahunan", "period_label": f"Tahun {y}"}
        if mode == "Rentang Tanggal":
            s, e = parse_date(start), parse_date(end)
            if s > e:
                raise ReportError("Tanggal awal tidak boleh lebih besar dari tanggal akhir.")
            return {"start": s, "end": e, "group": "day", "title": "Laporan Penjualan",
                    "period_label": f"{s:%d/%m/%Y} s.d. {e:%d/%m/%Y}"}
    except ValueError as exc:
        raise ReportError(str(exc)) from None
    raise ReportError("Jenis laporan tidak dikenal.")


def build_report(period):
    raw = transaction_service.report_data(
        period["start"].isoformat(), period["end"].isoformat(), period["group"]
    )
    rows = []
    for r in raw["rows"]:
        if period["group"] == "transaction":
            label = f"{r['key']}  |  {format_datetime(r['at'], False)[-5:]}  |  {r['cashier']}"
        elif period["group"] == "day":
            label = format_date_id(datetime.strptime(r["key"], "%Y-%m-%d").date())
        else:
            y, m = r["key"].split("-")
            label = f"{MONTH_NAMES[int(m) - 1]} {y}"
        rows.append((label, r["cnt"], r["total"]))
    count, total = raw["count"], raw["total"]
    return {
        "title": period["title"],
        "period_label": period["period_label"],
        "group": period["group"],
        "label_heading": {"transaction": "Transaksi", "day": "Tanggal", "month": "Bulan"}[period["group"]],
        "count": count,
        "total": total,
        "average": int(round(total / count)) if count else 0,
        "rows": rows,
    }


def default_filename(report):
    safe = "".join(ch if ch.isalnum() else "_" for ch in report["period_label"]).strip("_")
    return f"laporan_{safe}.pdf"


def export_pdf(report, path):
    """Tulis laporan ke file PDF (A4)."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import mm
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    except ImportError:
        raise ReportError("Pustaka ReportLab belum terpasang. Jalankan: pip install reportlab") from None

    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    store = settings_service.get_store()
    navy, light, border = colors.HexColor("#0B1F3A"), colors.HexColor("#F1F5F9"), colors.HexColor("#CBD5E1")
    styles = getSampleStyleSheet()
    h_store = ParagraphStyle("store", parent=styles["Title"], textColor=navy, fontSize=18, leading=22, spaceAfter=2)
    h_sub = ParagraphStyle("sub", parent=styles["Normal"], alignment=1, textColor=colors.HexColor("#475569"), fontSize=9)
    h_rep = ParagraphStyle("rep", parent=styles["Heading2"], textColor=navy, alignment=1, spaceBefore=10, spaceAfter=2)
    body = ParagraphStyle("body", parent=styles["Normal"], alignment=1, fontSize=10)

    story = [Paragraph(escape(store["store_name"]), h_store)]
    address = " | ".join(x for x in (store["store_address"], store["store_phone"]) if x)
    if address:
        story.append(Paragraph(escape(address), h_sub))
    story += [
        Paragraph(escape(report["title"].upper()), h_rep),
        Paragraph(escape(report["period_label"]), body),
        Spacer(1, 8 * mm),
    ]

    def table_style(extra=()):
        return TableStyle([
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.25, border),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            *extra,
        ])

    summary = Table(
        [["Total Omzet", format_rupiah(report["total"])],
         ["Jumlah Transaksi", format_number(report["count"])],
         ["Rata-rata per Transaksi", format_rupiah(report["average"])]],
        colWidths=[70 * mm, 60 * mm], hAlign="CENTER",
    )
    summary.setStyle(table_style([
        ("BACKGROUND", (0, 0), (0, -1), light),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
    ]))
    story += [summary, Spacer(1, 8 * mm)]

    if report["rows"]:
        data = [[report["label_heading"], "Jumlah Transaksi", "Omzet"]]
        data += [[label, format_number(cnt), format_rupiah(total)] for label, cnt, total in report["rows"]]
        data.append(["TOTAL", format_number(report["count"]), format_rupiah(report["total"])])
        detail = Table(data, colWidths=[88 * mm, 38 * mm, 44 * mm], repeatRows=1)
        detail.setStyle(table_style([
            ("BACKGROUND", (0, 0), (-1, 0), navy),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, light]),
            ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
            ("BACKGROUND", (0, -1), (-1, -1), light),
            ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ]))
        story.append(detail)
    else:
        story.append(Paragraph("Tidak ada transaksi pada periode ini.", body))

    stamp = datetime.now().strftime("%d/%m/%Y %H:%M")

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(20 * mm, 10 * mm, f"Dicetak: {stamp}")
        canvas.drawRightString(A4[0] - 20 * mm, 10 * mm, f"Halaman {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(
        path, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
        topMargin=18 * mm, bottomMargin=18 * mm, title=report["title"],
    )
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return path

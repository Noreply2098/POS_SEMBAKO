"""Laporan penjualan harian, bulanan, tahunan, atau rentang tanggal."""
import os
from datetime import date
from tkinter import filedialog

from database import REPORT_DIR
from services import report_service
from ui import *  # noqa: F401,F403
from utils import MONTH_NAMES, format_number, format_rupiah


class ReportsPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app, "Laporan Penjualan", "Omzet dan jumlah transaksi berdasarkan periode")
        self.report = None
        body = self.body
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(2, weight=1)

        bar = card(body)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        inner = ctk.CTkFrame(bar, fg_color="transparent")
        inner.pack(fill="x", padx=14, pady=12)
        label(inner, "Jenis Laporan", 12, color=MUTED).pack(side="left", padx=(0, 6))
        self.mode = combo(inner, report_service.MODES, width=160, state="readonly", command=lambda _v: self.on_mode())
        self.mode.set("Harian")
        self.mode.pack(side="left")
        self.holder = ctk.CTkFrame(inner, fg_color="transparent")
        self.holder.pack(side="left", padx=14)
        button(inner, "Ekspor PDF", self.export, "success", width=110).pack(side="right")
        button(inner, "Tampilkan", self.generate, "primary", width=105).pack(side="right", padx=8)

        today = date.today()
        self.g_day, self.day = self._group("Tanggal", lambda p: entry(p, "YYYY-MM-DD", width=125))
        self.g_month, self.month = self._group("Bulan", lambda p: combo(p, MONTH_NAMES, width=135, state="readonly"))
        self.g_year, self.year = self._group("Tahun", lambda p: entry(p, "2026", width=75))
        self.g_from, self.start = self._group("Dari", lambda p: entry(p, "YYYY-MM-DD", width=125))
        self.g_to, self.end = self._group("Sampai", lambda p: entry(p, "YYYY-MM-DD", width=125))
        for widget in (self.day, self.start, self.end):
            widget.insert(0, today.isoformat())
        self.year.insert(0, str(today.year))
        self.month.set(MONTH_NAMES[today.month - 1])

        cards = ctk.CTkFrame(body, fg_color="transparent")
        cards.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        cards.grid_columnconfigure((0, 1, 2), weight=1, uniform="r")
        self.c_total = StatCard(cards, "Total Omzet", GREEN)
        self.c_count = StatCard(cards, "Jumlah Transaksi", BLUE)
        self.c_avg = StatCard(cards, "Rata-rata per Transaksi", ORANGE)
        for i, stat in enumerate((self.c_total, self.c_count, self.c_avg)):
            stat.grid(row=0, column=i, sticky="ew", padx=(0, 12 if i < 2 else 0))

        self.table = DataTable(body, [
            ("label", "Keterangan", 420, "w"), ("count", "Jumlah Transaksi", 140, "e"), ("total", "Omzet", 160, "e"),
        ])
        self.table.grid(row=2, column=0, sticky="nsew")
        self.period_label = label(body, "", 12, color=MUTED, anchor="w")
        self.period_label.grid(row=3, column=0, sticky="ew", pady=(8, 0))
        self.on_mode()

    def _group(self, text, factory):
        frame = ctk.CTkFrame(self.holder, fg_color="transparent")
        label(frame, text, 12, color=MUTED).pack(side="left", padx=(0, 6))
        widget = factory(frame)
        widget.pack(side="left")
        return frame, widget

    def on_mode(self):
        for frame in (self.g_day, self.g_month, self.g_year, self.g_from, self.g_to):
            frame.pack_forget()
        layout = {
            "Harian": (self.g_day,),
            "Bulanan": (self.g_month, self.g_year),
            "Tahunan": (self.g_year,),
            "Rentang Tanggal": (self.g_from, self.g_to),
        }[self.mode.get()]
        for frame in layout:
            frame.pack(side="left", padx=(0, 12))

    def refresh(self):
        self.generate(silent=True)

    def generate(self, silent=False):
        try:
            period = report_service.resolve_period(
                self.mode.get(), day=self.day.get(), month=MONTH_NAMES.index(self.month.get()) + 1,
                year=self.year.get(), start=self.start.get(), end=self.end.get(),
            )
            report = report_service.build_report(period)
        except report_service.ReportError as exc:
            if not silent:
                show_warning(str(exc), "Periode Laporan")
            return None
        self.report = report
        self.c_total.set(format_rupiah(report["total"]))
        self.c_count.set(format_number(report["count"]))
        self.c_avg.set(format_rupiah(report["average"]))
        self.table.set_heading("label", report["label_heading"])
        self.table.set_rows([
            {"iid": i, "values": (name, format_number(cnt), format_rupiah(total))}
            for i, (name, cnt, total) in enumerate(report["rows"])
        ])
        self.period_label.configure(text=f"{report['title']}: {report['period_label']}")
        return report

    def export(self):
        report = self.generate()
        if report is None:
            return
        os.makedirs(REPORT_DIR, exist_ok=True)
        path = filedialog.asksaveasfilename(
            parent=self, title="Ekspor Laporan ke PDF", defaultextension=".pdf", initialdir=REPORT_DIR,
            initialfile=report_service.default_filename(report), filetypes=[("Dokumen PDF", "*.pdf")],
        )
        if not path:
            return
        try:
            report_service.export_pdf(report, path)
        except Exception as exc:  # noqa: BLE001
            show_error(f"Laporan gagal diekspor.\n\n{exc}")
            return
        show_info(f"Laporan berhasil diekspor:\n{path}")

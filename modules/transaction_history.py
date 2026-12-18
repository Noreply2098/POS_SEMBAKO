"""Riwayat transaksi: pencarian, filter tanggal, detail, struk, dan cetak ulang."""
from datetime import date

from modules.receipt_view import ReceiptWindow, SaleDetailWindow, print_dialog
from services import transaction_service
from ui import *  # noqa: F401,F403
from utils import format_datetime, format_number, format_rupiah, parse_date


class HistoryPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app, "Riwayat Transaksi", "Seluruh transaksi yang sudah berhasil")
        body = self.body
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)

        bar = card(body)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        inner = ctk.CTkFrame(bar, fg_color="transparent")
        inner.pack(fill="x", padx=14, pady=12)
        self.search = entry(inner, "No. transaksi…", width=190)
        self.search.pack(side="left")
        label(inner, "Dari", 12, color=MUTED).pack(side="left", padx=(14, 6))
        self.date_from = entry(inner, "YYYY-MM-DD", width=120)
        self.date_from.pack(side="left")
        label(inner, "Sampai", 12, color=MUTED).pack(side="left", padx=(14, 6))
        self.date_to = entry(inner, "YYYY-MM-DD", width=120)
        self.date_to.pack(side="left")
        button(inner, "Cari", self.load, "primary", width=80).pack(side="left", padx=(14, 4))
        button(inner, "Hari Ini", self.filter_today, "secondary", width=85).pack(side="left", padx=4)
        button(inner, "Reset", self.reset, "secondary", width=75).pack(side="left", padx=4)
        for widget in (self.search, self.date_from, self.date_to):
            widget.bind("<Return>", lambda _e: self.load())

        self.table = DataTable(body, [
            ("inv", "No. Transaksi", 160, "w"), ("time", "Tanggal & Waktu", 150, "w"), ("cashier", "Kasir", 140, "w"),
            ("items", "Item", 55, "center"), ("total", "Total", 105, "e"),
            ("cash", "Tunai", 105, "e"), ("change", "Kembali", 95, "e"),
        ])
        self.table.grid(row=1, column=0, sticky="nsew")
        self.table.on_double_click(self.show_detail)

        foot = ctk.CTkFrame(body, fg_color="transparent")
        foot.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        button(foot, "Detail", self.show_detail, "primary", width=100).pack(side="left")
        button(foot, "Lihat Struk", self.show_receipt, "secondary", width=110).pack(side="left", padx=8)
        button(foot, "Cetak Ulang", self.reprint, "success", width=110).pack(side="left")
        self.summary = label(foot, "", 13, "bold", anchor="e")
        self.summary.pack(side="right")

    def refresh(self):
        self.load()

    def _filters(self):
        try:
            start = parse_date(self.date_from.get()).isoformat() if self.date_from.get().strip() else None
            end = parse_date(self.date_to.get()).isoformat() if self.date_to.get().strip() else None
        except ValueError as exc:
            show_warning(str(exc), "Filter Tanggal")
            return None
        if start and end and start > end:
            show_warning("Tanggal awal tidak boleh lebih besar dari tanggal akhir.", "Filter Tanggal")
            return None
        return self.search.get().strip(), start, end

    def load(self):
        filters = self._filters()
        if filters is None:
            return
        search, start, end = filters
        sales = transaction_service.list_sales(search, start, end)
        self.table.set_rows([
            {"iid": s["sale_id"],
             "values": (s["invoice_number"], format_datetime(s["transaction_date"]), s["cashier"], s["item_count"],
                        format_number(s["total_amount"]), format_number(s["cash_amount"]), format_number(s["change_amount"]))}
            for s in sales
        ])
        summary = transaction_service.sales_summary(search, start, end)
        self.summary.configure(text=f"{format_number(summary['count'])} transaksi   |   Total: {format_rupiah(summary['total'])}")

    def filter_today(self):
        today = date.today().isoformat()
        for widget in (self.date_from, self.date_to):
            widget.delete(0, "end")
            widget.insert(0, today)
        self.load()

    def reset(self):
        for widget in (self.search, self.date_from, self.date_to):
            widget.delete(0, "end")
        self.load()

    def _selected(self):
        iid = self.table.selected_id()
        if iid is None:
            show_warning("Pilih transaksi dari tabel terlebih dahulu.")
            return None
        return int(iid)

    def show_detail(self):
        sale_id = self._selected()
        if sale_id is not None:
            SaleDetailWindow(self, sale_id)

    def show_receipt(self):
        sale_id = self._selected()
        if sale_id is not None:
            ReceiptWindow(self, sale_id)

    def reprint(self):
        sale_id = self._selected()
        if sale_id is not None:
            print_dialog(self, sale_id)

"""Jendela struk belanja dan detail transaksi."""
import os
from tkinter import filedialog

from database import RECEIPT_DIR
from services import receipt_service, transaction_service
from ui import *  # noqa: F401,F403
from utils import format_datetime, format_number, format_qty, format_rupiah


def save_pdf_dialog(parent, sale_id, invoice):
    """Minta lokasi simpan lalu tulis struk PDF."""
    os.makedirs(RECEIPT_DIR, exist_ok=True)
    path = filedialog.asksaveasfilename(
        parent=parent, title="Simpan Struk sebagai PDF", defaultextension=".pdf",
        initialdir=RECEIPT_DIR, initialfile=f"{invoice}.pdf", filetypes=[("Dokumen PDF", "*.pdf")],
    )
    if not path:
        return
    try:
        receipt_service.save_receipt_pdf(sale_id, path)
    except Exception as exc:  # noqa: BLE001 - tampilkan apa pun penyebabnya ke pengguna
        show_error(f"Struk gagal disimpan.\n\n{exc}", parent=parent)
        return
    show_info(f"Struk berhasil disimpan:\n{path}", parent=parent)


def print_dialog(parent, sale_id):
    try:
        path, printed = receipt_service.print_receipt(sale_id)
    except Exception as exc:  # noqa: BLE001
        show_error(f"Struk gagal dicetak.\n\n{exc}", parent=parent)
        return
    if printed:
        show_info("Struk dikirim ke printer melalui fasilitas cetak Windows.", parent=parent)
    else:
        show_info(
            "Pencetakan langsung hanya tersedia di Windows.\n"
            f"File struk PDF telah dibuat di:\n{path}", parent=parent,
        )


class ReceiptWindow(BaseDialog):
    def __init__(self, master, sale_id):
        self.sale_id = sale_id
        data = receipt_service.get_receipt_data(sale_id)
        self.invoice = data["sale"]["invoice_number"]
        super().__init__(master, f"Struk {self.invoice}", 450, 660)

        box = ctk.CTkTextbox(
            self, font=ctk.CTkFont(family="Courier New", size=13), fg_color="white", text_color="#111827",
            border_width=1, border_color=BORDER, wrap="none",
        )
        box.pack(fill="both", expand=True, padx=16, pady=(16, 8))
        box.insert("1.0", receipt_service.build_receipt_text(data))
        box.configure(state="disabled")

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=16, pady=(0, 16))
        bar.grid_columnconfigure((0, 1, 2), weight=1, uniform="b")
        button(bar, "Simpan PDF", lambda: save_pdf_dialog(self, sale_id, self.invoice), "primary", width=100).grid(row=0, column=0, sticky="ew", padx=4)
        button(bar, "Cetak", lambda: print_dialog(self, sale_id), "success", width=100).grid(row=0, column=1, sticky="ew", padx=4)
        button(bar, "Tutup", self.destroy, "secondary", width=100).grid(row=0, column=2, sticky="ew", padx=4)


class SaleDetailWindow(BaseDialog):
    def __init__(self, master, sale_id):
        sale = transaction_service.get_sale(sale_id)
        super().__init__(master, f"Detail {sale['invoice_number']}", 640, 560)
        self.sale = sale

        info = card(self)
        info.pack(fill="x", padx=16, pady=(16, 8))
        info.grid_columnconfigure((0, 1), weight=1)
        for i, (name, value) in enumerate([
            ("No. Transaksi", sale["invoice_number"]),
            ("Tanggal & Waktu", format_datetime(sale["transaction_date"])),
            ("Kasir", sale["cashier"]),
            ("Jumlah Jenis Barang", str(len(sale["items"]))),
        ]):
            cell = ctk.CTkFrame(info, fg_color="transparent")
            cell.grid(row=i // 2, column=i % 2, sticky="ew", padx=14, pady=8)
            label(cell, name, 11, color=MUTED, anchor="w").pack(fill="x")
            label(cell, value, 14, "bold", anchor="w").pack(fill="x")

        table = DataTable(self, [
            ("name", "Produk", 250, "w"), ("price", "Harga", 90, "e"),
            ("qty", "Jumlah", 70, "center"), ("sub", "Subtotal", 100, "e"),
        ], height=8)
        table.pack(fill="both", expand=True, padx=16, pady=4)
        table.set_rows([
            {"iid": it["item_id"], "values": (it["product_name"], format_number(it["unit_price"]),
                                               format_qty(it["quantity"]), format_number(it["subtotal"]))}
            for it in sale["items"]
        ])

        totals = card(self)
        totals.pack(fill="x", padx=16, pady=8)
        totals.grid_columnconfigure((0, 1, 2), weight=1, uniform="t")
        for i, (name, value, color) in enumerate([
            ("Total Pembayaran", sale["total_amount"], NAVY),
            ("Uang Tunai", sale["cash_amount"], NAVY),
            ("Kembalian", sale["change_amount"], GREEN),
        ]):
            cell = ctk.CTkFrame(totals, fg_color="transparent")
            cell.grid(row=0, column=i, sticky="ew", padx=14, pady=10)
            label(cell, name, 11, color=MUTED, anchor="w").pack(fill="x")
            label(cell, format_rupiah(value), 16, "bold", color=color, anchor="w").pack(fill="x")

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=16, pady=(0, 16))
        button(bar, "Tutup", self.destroy, "secondary", width=100).pack(side="right", padx=(8, 0))
        button(bar, "Lihat Struk", lambda: ReceiptWindow(self, sale_id), "primary", width=120).pack(side="right")

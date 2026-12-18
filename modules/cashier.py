"""Transaksi kasir: pilih produk, keranjang, pembayaran, dan checkout."""
from modules.receipt_view import ReceiptWindow
from services import product_service, transaction_service
from ui import *  # noqa: F401,F403
from utils import format_number, format_qty, format_rupiah, parse_money, parse_qty

EPS = 1e-6


class CashierPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app, "Transaksi Kasir", "Pilih produk, hitung total, lalu proses pembayaran")
        self.cart = {}          # product_id -> dict(name, price, qty, subtotal, unit)
        self.cat_ids = {}
        body = self.body
        body.grid_columnconfigure(0, weight=3, uniform="cols")
        body.grid_columnconfigure(1, weight=2, uniform="cols")
        body.grid_rowconfigure(0, weight=1)
        self._build_products(body)
        self._build_cart(body)

    # ---------- tampilan ----------
    def _build_products(self, body):
        box = Section(body, "Pilih Produk")
        box.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        c = box.content
        c.grid_columnconfigure(0, weight=1)
        c.grid_rowconfigure(1, weight=1)

        top = ctk.CTkFrame(c, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        top.grid_columnconfigure(0, weight=1)
        self.search = entry(top, "Cari kode atau nama produk…", width=150)
        self.search.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.search.bind("<KeyRelease>", lambda _e: self.load_products())
        self.cat_combo = combo(top, ["Semua Kategori"], width=200, state="readonly", command=lambda _v: self.load_products())
        self.cat_combo.grid(row=0, column=1)

        self.product_table = DataTable(c, [
            ("code", "Kode", 70, "w"), ("name", "Nama Produk", 220, "w"), ("unit", "Satuan", 65, "center"),
            ("price", "Harga", 85, "e"), ("stock", "Stok", 60, "e"),
        ])
        self.product_table.grid(row=1, column=0, sticky="nsew")
        self.product_table.on_double_click(self.add_selected)

        bar = ctk.CTkFrame(c, fg_color="transparent")
        bar.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        label(bar, "Jumlah:", 13, "bold").pack(side="left", padx=(0, 8))
        self.qty_entry = entry(bar, "1", width=90)
        self.qty_entry.insert(0, "1")
        self.qty_entry.pack(side="left")
        self.qty_entry.bind("<Return>", lambda _e: self.add_selected())
        button(bar, "Tambah ke Keranjang", self.add_selected, "primary", width=170).pack(side="left", padx=10)
        label(bar, "Klik 2x = tambah", 11, color=MUTED).pack(side="right")

    def _build_cart(self, body):
        box = Section(body, "Keranjang Belanja")
        box.grid(row=0, column=1, sticky="nsew")
        c = box.content
        c.grid_columnconfigure(0, weight=1)
        c.grid_rowconfigure(0, weight=1)

        self.cart_table = DataTable(c, [
            ("name", "Produk", 150, "w"), ("price", "Harga", 75, "e"),
            ("qty", "Jml", 50, "center"), ("sub", "Subtotal", 90, "e"),
        ], height=7)
        self.cart_table.grid(row=0, column=0, sticky="nsew")

        tools = ctk.CTkFrame(c, fg_color="transparent")
        tools.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        button(tools, "−", lambda: self.step_qty(-1), "secondary", width=38).pack(side="left")
        button(tools, "+", lambda: self.step_qty(1), "secondary", width=38).pack(side="left", padx=4)
        button(tools, "Ubah Jumlah", self.edit_qty, "secondary", width=105).pack(side="left", padx=(0, 4))
        button(tools, "Hapus", self.remove_selected, "danger", width=70).pack(side="left", padx=(0, 4))
        button(tools, "Kosongkan", self.clear_cart, "warning", width=90).pack(side="left")

        pay = ctk.CTkFrame(c, fg_color="#F8FAFC", corner_radius=10, border_width=1, border_color=BORDER)
        pay.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        pay.grid_columnconfigure(1, weight=1)
        label(pay, "TOTAL", 12, "bold", color=MUTED).grid(row=0, column=0, sticky="w", padx=14, pady=(10, 0))
        self.total_label = label(pay, "Rp 0", 26, "bold", anchor="e")
        self.total_label.grid(row=0, column=1, sticky="e", padx=14, pady=(10, 0))

        label(pay, "Uang Tunai", 12, "bold", color=MUTED).grid(row=1, column=0, sticky="w", padx=14, pady=(6, 0))
        self.cash_entry = entry(pay, "0", width=150, justify="right")
        self.cash_entry.grid(row=1, column=1, sticky="e", padx=14, pady=(6, 0))
        self.cash_entry.bind("<KeyRelease>", lambda _e: self.update_change())
        self.cash_entry.bind("<Return>", lambda _e: self.checkout())

        quick = ctk.CTkFrame(pay, fg_color="transparent")
        quick.grid(row=2, column=0, columnspan=2, sticky="e", padx=14, pady=(6, 0))
        button(quick, "Uang Pas", lambda: self.set_cash(self.cart_total()), "secondary", width=80, height=30).pack(side="left", padx=2)
        for amount in (50000, 100000):
            button(quick, format_number(amount), lambda a=amount: self.set_cash(a), "secondary", width=70, height=30).pack(side="left", padx=2)

        label(pay, "Kembalian", 12, "bold", color=MUTED).grid(row=3, column=0, sticky="w", padx=14, pady=(8, 0))
        self.change_label = label(pay, "Rp 0", 18, "bold", anchor="e")
        self.change_label.grid(row=3, column=1, sticky="e", padx=14, pady=(8, 0))

        button(pay, "PROSES CHECKOUT", self.checkout, "success", width=100, height=46).grid(
            row=4, column=0, columnspan=2, sticky="ew", padx=14, pady=14)

    # ---------- produk ----------
    def refresh(self):
        cats = product_service.list_categories()
        self.cat_ids = {c["category_name"]: c["category_id"] for c in cats}
        values = ["Semua Kategori"] + list(self.cat_ids)
        self.cat_combo.configure(values=values)
        if self.cat_combo.get() not in values:
            self.cat_combo.set("Semua Kategori")
        self.load_products()
        self.sync_cart_with_stock()

    def load_products(self):
        products = product_service.list_products(self.search.get().strip(), self.cat_ids.get(self.cat_combo.get()))
        self.product_table.set_rows([
            {"iid": p["product_id"],
             "tag": "empty" if p["stock"] <= 0 else ("low" if p["stock"] <= p["minimum_stock"] else None),
             "values": (p["product_code"], p["product_name"], p["unit"],
                        format_number(p["selling_price"]), format_qty(p["stock"]))}
            for p in products
        ])

    def sync_cart_with_stock(self):
        """Pastikan isi keranjang tidak melebihi stok terbaru (mis. setelah stok diedit)."""
        changed = False
        for pid in list(self.cart):
            p = product_service.get_product(pid)
            if p is None or p["stock"] <= 0:
                del self.cart[pid]
                changed = True
            elif self.cart[pid]["qty"] > p["stock"] + EPS:
                self._set_item(pid, p, p["stock"])
                changed = True
        if changed:
            self.render_cart()
            show_warning("Isi keranjang disesuaikan dengan stok terbaru.")

    # ---------- keranjang ----------
    def _set_item(self, pid, product, qty):
        qty = round(qty, 3)
        self.cart[pid] = {
            "name": product["product_name"], "unit": product["unit"], "price": product["selling_price"],
            "qty": qty, "subtotal": int(round(product["selling_price"] * qty)),
        }

    def cart_total(self):
        return sum(item["subtotal"] for item in self.cart.values())

    def add_selected(self):
        iid = self.product_table.selected_id()
        if iid is None:
            show_warning("Pilih produk dari daftar terlebih dahulu.")
            return
        try:
            qty = parse_qty(self.qty_entry.get())
        except ValueError:
            show_warning("Jumlah harus berupa angka, contoh: 1 atau 2,5.")
            return
        if qty <= 0:
            show_warning("Jumlah pembelian harus lebih dari nol.")
            return
        pid = int(iid)
        product = product_service.get_product(pid)
        if product is None:
            show_error("Produk tidak ditemukan. Muat ulang halaman ini.")
            return
        if product["stock"] <= 0:
            show_warning(f"Stok '{product['product_name']}' habis.")
            return
        new_qty = qty + self.cart.get(pid, {}).get("qty", 0)
        if new_qty > product["stock"] + EPS:
            show_warning(
                f"Jumlah melebihi stok tersedia.\nStok {product['product_name']}: "
                f"{format_qty(product['stock'])} {product['unit']}."
            )
            return
        self._set_item(pid, product, new_qty)
        self.render_cart(select=pid)
        self.qty_entry.delete(0, "end")
        self.qty_entry.insert(0, "1")

    def _selected_cart_id(self):
        iid = self.cart_table.selected_id()
        if iid is None:
            show_warning("Pilih item di keranjang terlebih dahulu.")
            return None
        return int(iid)

    def step_qty(self, delta):
        pid = self._selected_cart_id()
        if pid is None:
            return
        new_qty = self.cart[pid]["qty"] + delta
        if new_qty <= EPS:
            self.remove_item(pid)
            return
        self._apply_qty(pid, new_qty)

    def edit_qty(self):
        pid = self._selected_cart_id()
        if pid is None:
            return
        dialog = ctk.CTkInputDialog(text=f"Jumlah baru untuk\n{self.cart[pid]['name']}:", title="Ubah Jumlah")
        text = dialog.get_input()
        if text is None:
            return
        try:
            qty = parse_qty(text)
        except ValueError:
            show_warning("Jumlah harus berupa angka.")
            return
        if qty <= 0:
            show_warning("Jumlah pembelian harus lebih dari nol.\nGunakan tombol Hapus untuk membuang item.")
            return
        self._apply_qty(pid, qty)

    def _apply_qty(self, pid, qty):
        product = product_service.get_product(pid)
        if product is None:
            show_error("Produk tidak ditemukan.")
            return
        if qty > product["stock"] + EPS:
            show_warning(f"Jumlah melebihi stok tersedia ({format_qty(product['stock'])} {product['unit']}).")
            return
        self._set_item(pid, product, qty)
        self.render_cart(select=pid)

    def remove_selected(self):
        pid = self._selected_cart_id()
        if pid is not None:
            self.remove_item(pid)

    def remove_item(self, pid):
        self.cart.pop(pid, None)
        self.render_cart()

    def clear_cart(self, confirm=True):
        if not self.cart:
            return
        if confirm and not ask_yes_no("Kosongkan seluruh isi keranjang?"):
            return
        self.cart.clear()
        self.render_cart()

    def render_cart(self, select=None):
        self.cart_table.set_rows([
            {"iid": pid, "values": (it["name"], format_number(it["price"]), format_qty(it["qty"]), format_number(it["subtotal"]))}
            for pid, it in self.cart.items()
        ])
        if select is not None:
            self.cart_table.select(select)
        self.total_label.configure(text=format_rupiah(self.cart_total()))
        self.update_change()

    # ---------- pembayaran ----------
    def set_cash(self, amount):
        self.cash_entry.delete(0, "end")
        if amount:
            self.cash_entry.insert(0, format_number(amount))
        self.update_change()

    def update_change(self):
        text = self.cash_entry.get().strip()
        if not text:
            self.change_label.configure(text="Rp 0", text_color=NAVY)
            return
        try:
            diff = parse_money(text) - self.cart_total()
        except ValueError:
            self.change_label.configure(text="-", text_color=NAVY)
            return
        if diff >= 0:
            self.change_label.configure(text=format_rupiah(diff), text_color=GREEN)
        else:
            self.change_label.configure(text=f"Kurang {format_rupiah(-diff)}", text_color=RED)

    def checkout(self):
        if not self.cart:
            show_warning("Keranjang masih kosong. Tambahkan produk terlebih dahulu.")
            return
        total = self.cart_total()
        try:
            cash = parse_money(self.cash_entry.get())
        except ValueError:
            show_warning("Masukkan nominal uang tunai yang valid.")
            self.cash_entry.focus()
            return
        if cash < total:
            show_warning(f"Pembayaran kurang {format_rupiah(total - cash)}.\nTotal belanja: {format_rupiah(total)}.")
            return
        items = [{"product_id": pid, "quantity": it["qty"]} for pid, it in self.cart.items()]
        try:
            result = transaction_service.checkout(self.app.user["user_id"], items, cash)
        except transaction_service.TransactionError as exc:
            show_error(str(exc), "Checkout Ditolak")
            self.load_products()
            self.sync_cart_with_stock()
            return
        except Exception as exc:  # noqa: BLE001
            show_error(f"Transaksi gagal disimpan dan tidak mengurangi stok.\n\n{exc}")
            return
        self.cart.clear()
        self.render_cart()
        self.set_cash(0)
        self.load_products()
        ReceiptWindow(self, result["sale_id"])

"""Manajemen produk: tabel, pencarian, filter kategori, dan form tambah/edit/hapus."""
from services import product_service
from ui import *  # noqa: F401,F403
from utils import format_number, format_qty

UNITS = ["pcs", "pak", "kg", "liter", "botol", "sachet", "bungkus", "kaleng", "dus", "galon", "roll", "kotak", "cup"]


class ProductsPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app, "Manajemen Produk", "Kelola data barang, harga, dan stok")
        self.selected_id = None
        self.cat_ids = {}       # nama kategori -> id
        body = self.body
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=0, minsize=310)
        body.grid_rowconfigure(0, weight=1)
        self._build_list(body)
        self._build_form(body)

    # ---------- tampilan ----------
    def _build_list(self, body):
        box = Section(body, "Daftar Produk")
        box.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        c = box.content
        c.grid_columnconfigure(0, weight=1)
        c.grid_rowconfigure(1, weight=1)

        top = ctk.CTkFrame(c, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        top.grid_columnconfigure(0, weight=1)
        self.search = entry(top, "Cari kode atau nama produk…", width=150)
        self.search.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.search.bind("<KeyRelease>", lambda _e: self.load_table())
        self.filter_cat = combo(top, ["Semua Kategori"], width=220, state="readonly", command=lambda _v: self.load_table())
        self.filter_cat.grid(row=0, column=1)

        self.table = DataTable(c, [
            ("code", "Kode", 70, "w"), ("name", "Nama Produk", 190, "w"), ("cat", "Kategori", 165, "w"),
            ("unit", "Satuan", 60, "center"), ("price", "Harga", 80, "e"), ("stock", "Stok", 50, "e"),
            ("status", "Status", 90, "center"),
        ])
        self.table.grid(row=1, column=0, sticky="nsew")
        self.table.on_select(self.on_row_selected)

        self.count_label = label(c, "", 12, color=MUTED, anchor="w")
        self.count_label.grid(row=2, column=0, sticky="ew", pady=(6, 0))

    def _build_form(self, body):
        box = Section(body, "Form Produk", width=310)
        box.grid(row=0, column=1, sticky="ns")
        c = box.content
        c.grid_columnconfigure((0, 1), weight=1, uniform="f")

        def field(row, col, text, widget, span=1):
            label(c, text, 12, "bold", anchor="w").grid(row=row * 2, column=col, columnspan=span, sticky="ew", padx=4, pady=(6, 0))
            widget.grid(row=row * 2 + 1, column=col, columnspan=span, sticky="ew", padx=4, pady=(2, 0))
            return widget

        self.f_code = field(0, 0, "Kode Produk", entry(c, "contoh: BP-011", width=150), 2)
        self.f_name = field(1, 0, "Nama Produk", entry(c, "Nama barang", width=150), 2)
        self.f_cat = field(2, 0, "Kategori", combo(c, [""], width=150, state="readonly"), 2)
        self.f_unit = field(3, 0, "Satuan", combo(c, UNITS, width=100))
        self.f_price = field(3, 1, "Harga Jual (Rp)", entry(c, "0", width=100))
        self.f_stock = field(4, 0, "Stok", entry(c, "0", width=100))
        self.f_min = field(4, 1, "Batas Min. Stok", entry(c, "0", width=100))

        btns = ctk.CTkFrame(c, fg_color="transparent")
        btns.grid(row=10, column=0, columnspan=2, sticky="ew", pady=(16, 0))
        btns.grid_columnconfigure((0, 1), weight=1, uniform="b")
        button(btns, "Tambah", self.add, "success", width=100).grid(row=0, column=0, sticky="ew", padx=4, pady=4)
        button(btns, "Simpan Perubahan", self.save, "primary", width=100).grid(row=0, column=1, sticky="ew", padx=4, pady=4)
        button(btns, "Hapus", self.delete, "danger", width=100).grid(row=1, column=0, sticky="ew", padx=4, pady=4)
        button(btns, "Bersihkan", self.clear_form, "secondary", width=100).grid(row=1, column=1, sticky="ew", padx=4, pady=4)

        self.status = label(c, "", 12, color=GREEN, wraplength=270, justify="left", anchor="w")
        self.status.grid(row=11, column=0, columnspan=2, sticky="ew", padx=4, pady=(8, 0))

    # ---------- data ----------
    def refresh(self):
        cats = product_service.list_categories()
        self.cat_ids = {c["category_name"]: c["category_id"] for c in cats}
        names = list(self.cat_ids)
        self.filter_cat.configure(values=["Semua Kategori"] + names)
        if self.filter_cat.get() not in ["Semua Kategori"] + names:
            self.filter_cat.set("Semua Kategori")
        self.f_cat.configure(values=names)
        if self.f_cat.get() not in names and names:
            self.f_cat.set(names[0])
        self.load_table()

    def load_table(self, select=None):
        category_id = self.cat_ids.get(self.filter_cat.get())
        products = product_service.list_products(self.search.get().strip(), category_id)
        rows = []
        for p in products:
            if p["stock"] <= 0:
                status, tag = "Habis", "empty"
            elif p["stock"] <= p["minimum_stock"]:
                status, tag = "Stok Menipis", "low"
            else:
                status, tag = "Aman", None
            rows.append({
                "iid": p["product_id"], "tag": tag,
                "values": (p["product_code"], p["product_name"], p["category_name"], p["unit"],
                           format_number(p["selling_price"]), format_qty(p["stock"]), status),
            })
        self.table.set_rows(rows)
        self.count_label.configure(text=f"{len(rows)} produk ditampilkan")
        if select is not None:
            self.table.select(select)

    # ---------- form ----------
    def _set(self, widget, text):
        widget.delete(0, "end")
        widget.insert(0, text)

    def on_row_selected(self):
        iid = self.table.selected_id()
        if iid is None:
            return
        p = product_service.get_product(int(iid))
        if p is None:
            return
        self.selected_id = p["product_id"]
        self._set(self.f_code, p["product_code"])
        self._set(self.f_name, p["product_name"])
        self.f_cat.set(p["category_name"])
        self.f_unit.set(p["unit"])
        self._set(self.f_price, str(p["selling_price"]))
        self._set(self.f_stock, format_qty(p["stock"]))
        self._set(self.f_min, format_qty(p["minimum_stock"]))
        self.status.configure(text="")

    def clear_form(self):
        self.selected_id = None
        for widget in (self.f_code, self.f_name, self.f_price, self.f_stock, self.f_min):
            widget.delete(0, "end")
        self.f_unit.set("pcs")
        names = list(self.cat_ids)
        if names:
            self.f_cat.set(names[0])
        self.table.tree.selection_remove(self.table.tree.selection())
        self.status.configure(text="")
        self.f_code.focus()

    def _form_data(self):
        return {
            "product_code": self.f_code.get(), "product_name": self.f_name.get(),
            "category_id": self.cat_ids.get(self.f_cat.get()), "unit": self.f_unit.get(),
            "selling_price": self.f_price.get(), "stock": self.f_stock.get(),
            "minimum_stock": self.f_min.get(),
        }

    def _notify(self, text):
        self.status.configure(text=text, text_color=GREEN)

    def add(self):
        try:
            pid = product_service.add_product(self._form_data())
        except product_service.ProductError as exc:
            show_warning(str(exc), "Data Produk Tidak Valid")
            return
        self.selected_id = pid
        self.load_table(select=pid)
        self._notify("Produk baru berhasil ditambahkan.")

    def save(self):
        if self.selected_id is None:
            show_warning("Pilih produk dari tabel terlebih dahulu untuk mengubah datanya.")
            return
        try:
            product_service.update_product(self.selected_id, self._form_data())
        except product_service.ProductError as exc:
            show_warning(str(exc), "Data Produk Tidak Valid")
            return
        self.load_table(select=self.selected_id)
        self._notify("Perubahan produk berhasil disimpan.")

    def delete(self):
        if self.selected_id is None:
            show_warning("Pilih produk dari tabel terlebih dahulu.")
            return
        name = self.f_name.get() or "produk ini"
        if not ask_yes_no(f"Hapus produk '{name}'?\n\nRiwayat transaksi lama tetap tersimpan."):
            return
        try:
            product_service.delete_product(self.selected_id)
        except product_service.ProductError as exc:
            show_error(str(exc))
            return
        self.clear_form()
        self.load_table()
        self._notify("Produk berhasil dihapus.")

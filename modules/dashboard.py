"""Dashboard: ringkasan aktivitas toko."""
from services import product_service, transaction_service
from ui import *  # noqa: F401,F403
from utils import DAY_SHORT, format_datetime, format_number, format_qty, format_rupiah


class DashboardPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app, "Dashboard", "Ringkasan aktivitas toko hari ini")
        body = self.body
        body.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="stat")
        body.grid_rowconfigure((1, 2), weight=1)

        specs = [
            ("products", "Total Produk", BLUE),
            ("categories", "Jumlah Kategori", "#7C3AED"),
            ("trx", "Transaksi Hari Ini", GREEN),
            ("revenue", "Pendapatan Hari Ini", ORANGE),
        ]
        self.cards = {}
        for i, (key, title, accent) in enumerate(specs):
            stat = StatCard(body, title, accent)
            stat.grid(row=0, column=i, sticky="ew", padx=(0, 12 if i < 3 else 0), pady=(0, 12))
            self.cards[key] = stat

        chart_box = Section(body, "Penjualan 7 Hari Terakhir")
        chart_box.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=(0, 12), pady=(0, 12))
        chart_box.content.grid_columnconfigure(0, weight=1)
        chart_box.content.grid_rowconfigure(0, weight=1)
        self.chart = BarChart(chart_box.content)
        self.chart.grid(row=0, column=0, sticky="nsew")

        self.low_box = Section(body, "Stok Menipis")
        self.low_box.grid(row=1, column=2, columnspan=2, sticky="nsew", pady=(0, 12))
        self.low_table = DataTable(
            self.low_box.content,
            [("code", "Kode", 70, "w"), ("name", "Produk", 190, "w"), ("stock", "Stok", 60, "e"), ("min", "Min", 50, "e")],
            height=5,
        )
        self.low_table.pack(fill="both", expand=True)

        recent_box = Section(body, "Transaksi Terbaru")
        recent_box.grid(row=2, column=0, columnspan=4, sticky="nsew")
        self.recent_table = DataTable(
            recent_box.content,
            [("inv", "No. Transaksi", 170, "w"), ("time", "Waktu", 150, "w"), ("cashier", "Kasir", 160, "w"),
             ("items", "Item", 60, "center"), ("total", "Total", 130, "e")],
            height=5,
        )
        self.recent_table.pack(fill="both", expand=True)

    def refresh(self):
        today = transaction_service.today_summary()
        self.cards["products"].set(format_number(product_service.count_products()))
        self.cards["categories"].set(format_number(product_service.count_categories()))
        self.cards["trx"].set(format_number(today["count"]))
        self.cards["revenue"].set(format_rupiah(today["total"]))

        low = product_service.low_stock_products()
        self.low_box.set_title(f"Stok Menipis ({len(low)})")
        self.low_table.set_rows([
            {"iid": p["product_id"],
             "values": (p["product_code"], p["product_name"], format_qty(p["stock"]), format_qty(p["minimum_stock"])),
             "tag": "empty" if p["stock"] <= 0 else "low"}
            for p in low
        ])

        self.chart.set_data([(f"{DAY_SHORT[d.weekday()]} {d.day}", total) for d, total in transaction_service.sales_last_days(7)])

        self.recent_table.set_rows([
            {"iid": s["sale_id"],
             "values": (s["invoice_number"], format_datetime(s["transaction_date"]), s["cashier"],
                        s["item_count"], format_rupiah(s["total_amount"]))}
            for s in transaction_service.recent_sales(8)
        ])

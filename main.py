"""POS SEMBAKO — aplikasi kasir desktop (CustomTkinter + SQLite).

Jalankan dengan:  python main.py
"""
import customtkinter as ctk

from database import init_db
from modules.cashier import CashierPage
from modules.dashboard import DashboardPage
from modules.login import LoginFrame
from modules.products import ProductsPage
from modules.reports import ReportsPage
from modules.settings import SettingsPage
from modules.transaction_history import HistoryPage
from services import auth_service, settings_service
from ui import BG, BLUE, BLUE_D, NAVY, NAVY_2, F, ask_yes_no, init_style, label, load_logo, show_warning

# (kunci, judul menu, kelas halaman, hanya admin?)
NAV_ITEMS = [
    ("dashboard", "Dashboard", DashboardPage, False),
    ("products", "Manajemen Produk", ProductsPage, True),
    ("cashier", "Transaksi Kasir", CashierPage, False),
    ("history", "Riwayat Transaksi", HistoryPage, False),
    ("reports", "Laporan Penjualan", ReportsPage, True),
    ("settings", "Pengaturan", SettingsPage, False),
]


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("POS SEMBAKO")
        self.configure(fg_color=BG)
        width, height = 1280, 780
        x = max(0, (self.winfo_screenwidth() - width) // 2)
        y = max(0, (self.winfo_screenheight() - height) // 2 - 20)
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.minsize(1100, 680)
        init_style()
        if self.tk.call("tk", "windowingsystem") == "win32":
            self.after(100, lambda: self.state("zoomed"))  # mulai maksimal di Windows

        self.user = None
        self.pages = {}
        self.nav_buttons = {}
        self.current_key = None
        self.login_frame = None
        self.main_frame = None
        self.show_login()

    # ---------- login / logout ----------
    def show_login(self):
        self.login_frame = LoginFrame(self, self.on_login)
        self.login_frame.pack(fill="both", expand=True)

    def on_login(self, user):
        self.user = user
        self.login_frame.destroy()
        self.login_frame = None
        self.build_main()
        self.navigate("dashboard")

    def logout(self):
        if not ask_yes_no("Keluar dari akun ini?", "Logout"):
            return
        for page in self.pages.values():
            page.destroy()
        self.pages, self.nav_buttons, self.current_key, self.user = {}, {}, None, None
        self.main_frame.destroy()
        self.main_frame = None
        self.show_login()

    # ---------- kerangka utama ----------
    def build_main(self):
        self.main_frame = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        self.main_frame.pack(fill="both", expand=True)
        self.main_frame.grid_columnconfigure(1, weight=1)
        self.main_frame.grid_rowconfigure(0, weight=1)

        side = ctk.CTkFrame(self.main_frame, width=250, fg_color=NAVY, corner_radius=0)
        side.grid(row=0, column=0, sticky="ns")
        side.pack_propagate(False)

        brand = ctk.CTkFrame(side, fg_color="transparent")
        brand.pack(fill="x", padx=18, pady=(24, 22))
        logo = load_logo((44, 44))
        if logo:
            ctk.CTkLabel(brand, image=logo, text="").pack(side="left")
        titles = ctk.CTkFrame(brand, fg_color="transparent")
        titles.pack(side="left", padx=(10, 0))
        label(titles, "POS SEMBAKO", 17, "bold", color="white", anchor="w").pack(anchor="w")
        self.store_label = label(titles, "", 11, color="#94A3B8", anchor="w")
        self.store_label.pack(anchor="w")

        footer = ctk.CTkFrame(side, fg_color=NAVY_2, corner_radius=10)
        footer.pack(side="bottom", fill="x", padx=14, pady=16)
        self.user_name_label = label(footer, "", 13, "bold", color="white", anchor="w")
        self.user_name_label.pack(fill="x", padx=12, pady=(10, 0))
        self.user_role_label = label(footer, "", 11, color="#94A3B8", anchor="w")
        self.user_role_label.pack(fill="x", padx=12)
        ctk.CTkButton(
            footer, text="Logout", command=self.logout, height=34, corner_radius=8, fg_color="#B91C1C",
            hover_color="#991B1B", font=F(13, "bold"),
        ).pack(fill="x", padx=12, pady=12)

        nav = ctk.CTkFrame(side, fg_color="transparent")
        nav.pack(fill="x", padx=2)
        is_admin = self.user["role"] == "admin"
        for key, title, _cls, admin_only in NAV_ITEMS:
            if admin_only and not is_admin:
                continue
            btn = ctk.CTkButton(
                nav, text=f"   {title}", anchor="w", height=44, corner_radius=8, fg_color="transparent",
                hover_color=NAVY_2, text_color="#CBD5E1", font=F(14, "bold"),
                command=lambda k=key: self.navigate(k),
            )
            btn.pack(fill="x", padx=14, pady=3)
            self.nav_buttons[key] = btn

        self.content = ctk.CTkFrame(self.main_frame, fg_color=BG, corner_radius=0)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)
        self.refresh_store_name()
        self.refresh_user_info()

    def refresh_store_name(self):
        name = settings_service.get_store()["store_name"]
        self.store_label.configure(text=name if len(name) <= 26 else name[:25] + "…")

    def refresh_user_info(self):
        self.user_name_label.configure(text=self.user["full_name"])
        self.user_role_label.configure(text="Administrator" if self.user["role"] == "admin" else "Kasir")

    # ---------- navigasi ----------
    def navigate(self, key):
        spec = next((item for item in NAV_ITEMS if item[0] == key), None)
        if spec is None:
            return
        if spec[3] and self.user["role"] != "admin":
            show_warning("Menu ini hanya dapat diakses oleh administrator.", "Akses Ditolak")
            return
        if self.current_key and self.current_key in self.pages:
            self.pages[self.current_key].grid_forget()
        page = self.pages.get(key)
        if page is None:
            page = spec[2](self.content, self)
            self.pages[key] = page
        page.grid(row=0, column=0, sticky="nsew")
        self.current_key = key
        for k, btn in self.nav_buttons.items():
            if k == key:
                btn.configure(fg_color=BLUE, hover_color=BLUE_D, text_color="white")
            else:
                btn.configure(fg_color="transparent", hover_color=NAVY_2, text_color="#CBD5E1")
        page.refresh()


def main():
    init_db()
    auth_service.ensure_default_users()
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")
    App().mainloop()


if __name__ == "__main__":
    main()

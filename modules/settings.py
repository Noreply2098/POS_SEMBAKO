"""Pengaturan: identitas toko, akun saya, dan (khusus admin) pengelolaan pengguna."""
from services import auth_service, settings_service
from ui import *  # noqa: F401,F403


class SettingsPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app, "Pengaturan", "Identitas toko dan pengaturan akun")
        self.is_admin = app.user["role"] == "admin"
        scroll = ctk.CTkScrollableFrame(self.body, fg_color="transparent")
        scroll.pack(fill="both", expand=True)
        scroll.grid_columnconfigure(0, weight=1, uniform="s")
        if self.is_admin:
            scroll.grid_columnconfigure(1, weight=1, uniform="s")

        left = ctk.CTkFrame(scroll, fg_color="transparent")
        left.grid(row=0, column=0, sticky="new", padx=(0, 12 if self.is_admin else 0))
        left.grid_columnconfigure(0, weight=1)
        row = 0
        if self.is_admin:
            self._build_store(left, row)
            row += 1
        self._build_account(left, row)

        if self.is_admin:
            right = ctk.CTkFrame(scroll, fg_color="transparent")
            right.grid(row=0, column=1, sticky="new")
            right.grid_columnconfigure(0, weight=1)
            self._build_users(right)

    # ---------- helpers ----------
    def _field(self, parent, text, widget, row):
        label(parent, text, 12, "bold", anchor="w").grid(row=row * 2, column=0, sticky="ew", padx=4, pady=(6, 0))
        widget.grid(row=row * 2 + 1, column=0, sticky="ew", padx=4, pady=(2, 0))
        return widget

    @staticmethod
    def _fill(widget, text):
        widget.delete(0, "end")
        widget.insert(0, text or "")

    # ---------- identitas toko ----------
    def _build_store(self, parent, row):
        box = Section(parent, "Identitas Toko")
        box.grid(row=row, column=0, sticky="ew", pady=(0, 12))
        c = box.content
        c.grid_columnconfigure(0, weight=1)
        store = settings_service.get_store()
        self.s_name = self._field(c, "Nama Toko", entry(c, "Nama toko", width=200), 0)
        self.s_address = self._field(c, "Alamat", entry(c, "Alamat toko", width=200), 1)
        self.s_phone = self._field(c, "Nomor Telepon", entry(c, "08xx-xxxx-xxxx", width=200), 2)
        self._fill(self.s_name, store["store_name"])
        self._fill(self.s_address, store["store_address"])
        self._fill(self.s_phone, store["store_phone"])
        label(c, "Informasi ini otomatis tampil pada struk dan laporan PDF.", 11, color=MUTED, anchor="w").grid(
            row=6, column=0, sticky="ew", padx=4, pady=(8, 0))
        button(c, "Simpan Identitas Toko", self.save_store, "primary", width=200).grid(row=7, column=0, sticky="w", padx=4, pady=(10, 0))
        self.store_status = label(c, "", 12, color=GREEN, anchor="w")
        self.store_status.grid(row=8, column=0, sticky="ew", padx=4, pady=(6, 0))

    def save_store(self):
        try:
            settings_service.save_store(self.s_name.get(), self.s_address.get(), self.s_phone.get())
        except settings_service.SettingsError as exc:
            show_warning(str(exc))
            return
        self.app.refresh_store_name()
        self.store_status.configure(text="Identitas toko berhasil disimpan.")

    # ---------- akun saya ----------
    def _build_account(self, parent, row):
        box = Section(parent, "Akun Saya")
        box.grid(row=row, column=0, sticky="ew", pady=(0, 12))
        c = box.content
        c.grid_columnconfigure(0, weight=1)
        user = self.app.user
        label(c, f"Username: {user['username']}   |   Peran: {user['role']}", 12, color=MUTED, anchor="w").grid(
            row=0, column=0, sticky="ew", padx=4, pady=(0, 2))
        self.a_name = self._field(c, "Nama Lengkap" + (" (Nama Administrator)" if self.is_admin else ""), entry(c, "", width=200), 1)
        self._fill(self.a_name, user["full_name"])
        button(c, "Simpan Nama", self.save_name, "primary", width=140).grid(row=4, column=0, sticky="w", padx=4, pady=(10, 4))

        label(c, "Ubah Password", 13, "bold", anchor="w").grid(row=5, column=0, sticky="ew", padx=4, pady=(14, 0))
        self.p_old = self._field(c, "Password Lama", entry(c, "", width=200, show="•"), 3)
        self.p_new = self._field(c, "Password Baru (minimal 6 karakter)", entry(c, "", width=200, show="•"), 4)
        self.p_confirm = self._field(c, "Konfirmasi Password Baru", entry(c, "", width=200, show="•"), 5)
        button(c, "Ubah Password", self.change_password, "primary", width=140).grid(row=14, column=0, sticky="w", padx=4, pady=(12, 0))
        self.account_status = label(c, "", 12, color=GREEN, anchor="w")
        self.account_status.grid(row=15, column=0, sticky="ew", padx=4, pady=(6, 0))

    def save_name(self):
        try:
            name = auth_service.update_full_name(self.app.user["user_id"], self.a_name.get())
        except auth_service.AuthError as exc:
            show_warning(str(exc))
            return
        self.app.user["full_name"] = name
        self.app.refresh_user_info()
        self.account_status.configure(text="Nama berhasil diperbarui.", text_color=GREEN)

    def change_password(self):
        try:
            auth_service.change_password(
                self.app.user["user_id"], self.p_old.get(), self.p_new.get(), self.p_confirm.get())
        except auth_service.AuthError as exc:
            show_warning(str(exc), "Ubah Password")
            return
        for widget in (self.p_old, self.p_new, self.p_confirm):
            widget.delete(0, "end")
        self.account_status.configure(text="Password berhasil diubah.", text_color=GREEN)

    # ---------- pengguna (admin) ----------
    def _build_users(self, parent):
        box = Section(parent, "Pengguna Aplikasi")
        box.grid(row=0, column=0, sticky="ew")
        c = box.content
        c.grid_columnconfigure(0, weight=1)
        self.user_table = DataTable(c, [
            ("username", "Username", 110, "w"), ("name", "Nama Lengkap", 170, "w"), ("role", "Peran", 70, "center"),
        ], height=6)
        self.user_table.grid(row=0, column=0, sticky="ew", padx=4)
        button(c, "Hapus Pengguna Terpilih", self.delete_user, "danger", width=200).grid(row=1, column=0, sticky="w", padx=4, pady=(8, 0))

        label(c, "Tambah Pengguna Baru", 13, "bold", anchor="w").grid(row=2, column=0, sticky="ew", padx=4, pady=(16, 0))
        form = ctk.CTkFrame(c, fg_color="transparent")
        form.grid(row=3, column=0, sticky="ew")
        form.grid_columnconfigure(0, weight=1)
        self.u_name = self._field(form, "Username", entry(form, "minimal 3 karakter", width=200), 0)
        self.u_full = self._field(form, "Nama Lengkap", entry(form, "", width=200), 1)
        self.u_pass = self._field(form, "Password (minimal 6 karakter)", entry(form, "", width=200, show="•"), 2)
        self.u_role = self._field(form, "Peran", combo(form, ["kasir", "admin"], width=200, state="readonly"), 3)
        self.u_role.set("kasir")
        button(c, "Tambah Pengguna", self.add_user, "success", width=160).grid(row=4, column=0, sticky="w", padx=4, pady=(12, 0))
        self.user_status = label(c, "", 12, color=GREEN, anchor="w")
        self.user_status.grid(row=5, column=0, sticky="ew", padx=4, pady=(6, 0))
        self.load_users()

    def load_users(self):
        self.user_table.set_rows([
            {"iid": u["user_id"], "values": (u["username"], u["full_name"], u["role"])}
            for u in auth_service.list_users()
        ])

    def add_user(self):
        try:
            auth_service.add_user(self.u_name.get(), self.u_full.get(), self.u_pass.get(), self.u_role.get())
        except auth_service.AuthError as exc:
            show_warning(str(exc), "Tambah Pengguna")
            return
        for widget in (self.u_name, self.u_full, self.u_pass):
            widget.delete(0, "end")
        self.load_users()
        self.user_status.configure(text="Pengguna baru berhasil ditambahkan.", text_color=GREEN)

    def delete_user(self):
        iid = self.user_table.selected_id()
        if iid is None:
            show_warning("Pilih pengguna dari tabel terlebih dahulu.")
            return
        if not ask_yes_no("Hapus pengguna yang dipilih?"):
            return
        try:
            auth_service.delete_user(int(iid), self.app.user["user_id"])
        except auth_service.AuthError as exc:
            show_warning(str(exc), "Hapus Pengguna")
            return
        self.load_users()
        self.user_status.configure(text="Pengguna berhasil dihapus.", text_color=GREEN)

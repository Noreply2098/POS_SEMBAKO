"""Halaman login."""
from services import auth_service
from ui import *  # noqa: F401,F403


class LoginFrame(ctk.CTkFrame):
    def __init__(self, master, on_success):
        super().__init__(master, fg_color=NAVY, corner_radius=0)
        self.on_success = on_success

        panel = ctk.CTkFrame(self, width=420, height=590, fg_color="white", corner_radius=18)
        panel.place(relx=0.5, rely=0.5, anchor="center")
        panel.pack_propagate(False)

        logo = load_logo((84, 84))
        if logo:
            ctk.CTkLabel(panel, image=logo, text="").pack(pady=(34, 8))
        else:
            badge = ctk.CTkFrame(panel, width=84, height=84, fg_color=BLUE, corner_radius=20)
            badge.pack(pady=(34, 8))
            badge.pack_propagate(False)
            label(badge, "PS", 28, "bold", color="white").place(relx=0.5, rely=0.5, anchor="center")

        label(panel, "POS SEMBAKO", 26, "bold").pack()
        label(panel, "Sistem Kasir dan Manajemen Penjualan", 12, color=MUTED).pack(pady=(2, 24))

        label(panel, "Username", 12, "bold", anchor="w").pack(fill="x", padx=40)
        self.username = entry(panel, "Masukkan username", width=340)
        self.username.pack(padx=40, pady=(4, 12))

        label(panel, "Password", 12, "bold", anchor="w").pack(fill="x", padx=40)
        self.password = entry(panel, "Masukkan password", width=340, show="•")
        self.password.pack(padx=40, pady=(4, 8))

        self.show_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            panel, text="Tampilkan password", variable=self.show_var, command=self._toggle_password,
            font=F(12), text_color=MUTED, fg_color=BLUE, hover_color=BLUE_D, checkbox_width=18, checkbox_height=18,
        ).pack(anchor="w", padx=40, pady=(0, 6))

        self.message = label(panel, "", 12, color=RED, wraplength=340)
        self.message.pack(pady=(2, 6))
        button(panel, "Masuk", self.submit, width=340, height=42).pack(padx=40)

        if auth_service.default_admin_active():
            label(panel, "Akun awal: admin / admin123\n(segera ganti di menu Pengaturan)", 11, color=MUTED).pack(pady=(16, 0))

        for widget in (self.username, self.password):
            widget.bind("<Return>", lambda _e: self.submit())
        self.after(250, self.username.focus)

    def _toggle_password(self):
        self.password.configure(show="" if self.show_var.get() else "•")

    def submit(self):
        username, password = self.username.get().strip(), self.password.get()
        if not username or not password:
            self.message.configure(text="Username dan password wajib diisi.")
            return
        user = auth_service.login(username, password)
        if user is None:
            self.message.configure(text="Username atau password salah.")
            self.password.delete(0, "end")
            self.password.focus()
            return
        self.on_success(user)

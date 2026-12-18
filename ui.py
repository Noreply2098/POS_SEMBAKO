"""Komponen antarmuka bersama: warna tema, font, widget, tabel, grafik, dan dialog dasar."""
import os
import tkinter as tk
from tkinter import messagebox, ttk

import customtkinter as ctk

from database import ASSETS_DIR
from utils import short_rupiah

__all__ = [
    "ctk", "tk", "ttk",
    "NAVY", "NAVY_2", "BLUE", "BLUE_D", "BG", "GREEN", "GREEN_D", "ORANGE", "RED", "RED_D", "MUTED", "BORDER",
    "FONT_FAMILY", "F", "label", "entry", "combo", "button", "card",
    "Section", "StatCard", "Page", "DataTable", "BarChart", "BaseDialog",
    "init_style", "load_logo", "show_info", "show_error", "show_warning", "ask_yes_no",
]

# Palet "Modern POS — Navy & Blue"
NAVY = "#0B1F3A"      # sidebar & teks utama
NAVY_2 = "#16325C"    # hover sidebar
BLUE = "#2563EB"      # tombol utama
BLUE_D = "#1D4ED8"
BG = "#F1F5F9"        # latar halaman (abu-abu sangat terang)
GREEN = "#16A34A"     # berhasil
GREEN_D = "#15803D"
ORANGE = "#EA580C"    # peringatan
RED = "#DC2626"       # hapus
RED_D = "#B91C1C"
MUTED = "#64748B"
BORDER = "#E2E8F0"
FONT_FAMILY = "Segoe UI"


def F(size=13, weight="normal"):
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)


def label(master, text="", size=13, weight="normal", color=NAVY, **kw):
    return ctk.CTkLabel(master, text=text, font=F(size, weight), text_color=color, **kw)


def entry(master, placeholder="", width=200, **kw):
    return ctk.CTkEntry(
        master, placeholder_text=placeholder, width=width, height=36, corner_radius=8,
        border_width=1, border_color="#CBD5E1", fg_color="white", text_color=NAVY,
        placeholder_text_color="#94A3B8", font=F(13), **kw,
    )


def combo(master, values, width=200, command=None, **kw):
    return ctk.CTkComboBox(
        master, values=values, width=width, height=36, corner_radius=8, border_width=1,
        border_color="#CBD5E1", fg_color="white", button_color=BLUE, button_hover_color=BLUE_D,
        text_color=NAVY, dropdown_fg_color="white", dropdown_text_color=NAVY,
        dropdown_hover_color="#DBEAFE", font=F(13), dropdown_font=F(13), command=command, **kw,
    )


_BUTTON_KINDS = {
    "primary": (BLUE, BLUE_D, "white"),
    "success": (GREEN, GREEN_D, "white"),
    "danger": (RED, RED_D, "white"),
    "warning": (ORANGE, "#C2410C", "white"),
    "secondary": ("#E2E8F0", "#CBD5E1", NAVY),
}


def button(master, text, command=None, kind="primary", width=120, height=36, **kw):
    fg, hover, text_color = _BUTTON_KINDS[kind]
    return ctk.CTkButton(
        master, text=text, command=command, width=width, height=height, corner_radius=8,
        fg_color=fg, hover_color=hover, text_color=text_color, font=F(13, "bold"), **kw,
    )


def card(master, **kw):
    return ctk.CTkFrame(master, fg_color="white", corner_radius=12, border_width=1, border_color=BORDER, **kw)


def load_logo(size):
    """Muat assets/logo.png sebagai CTkImage; None bila tidak tersedia."""
    path = os.path.join(ASSETS_DIR, "logo.png")
    if not os.path.exists(path):
        return None
    try:
        from PIL import Image
        return ctk.CTkImage(light_image=Image.open(path), size=size)
    except Exception:
        return None


def show_info(message, title="Informasi", parent=None):
    messagebox.showinfo(title, message, parent=parent)


def show_warning(message, title="Perhatian", parent=None):
    messagebox.showwarning(title, message, parent=parent)


def show_error(message, title="Terjadi Kesalahan", parent=None):
    messagebox.showerror(title, message, parent=parent)


def ask_yes_no(message, title="Konfirmasi", parent=None):
    return messagebox.askyesno(title, message, parent=parent)


def init_style():
    """Gaya tabel (ttk.Treeview) agar serasi dengan tema. Panggil setelah jendela utama dibuat."""
    style = ttk.Style()
    style.theme_use("clam")
    style.configure(
        "POS.Treeview", background="white", fieldbackground="white", foreground=NAVY,
        rowheight=30, borderwidth=0, font=(FONT_FAMILY, 10),
    )
    style.configure(
        "POS.Treeview.Heading", background=NAVY, foreground="white", relief="flat",
        font=(FONT_FAMILY, 10, "bold"), padding=(6, 7),
    )
    style.map("POS.Treeview", background=[("selected", BLUE)], foreground=[("selected", "white")])
    style.map("POS.Treeview.Heading", background=[("active", NAVY_2)])
    style.configure(
        "Vertical.TScrollbar", background="#CBD5E1", troughcolor="#F8FAFC", bordercolor="#F8FAFC",
        arrowcolor=NAVY, relief="flat",
    )


class Section(ctk.CTkFrame):
    """Panel putih berjudul. Isi diletakkan pada `self.content`."""

    def __init__(self, master, title, **kw):
        super().__init__(master, fg_color="white", corner_radius=12, border_width=1, border_color=BORDER, **kw)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.header = label(self, title, 14, "bold", anchor="w")
        self.header.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 6))
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

    def set_title(self, text):
        self.header.configure(text=text)


class StatCard(ctk.CTkFrame):
    """Kartu statistik dengan aksen warna di sisi kiri."""

    def __init__(self, master, title, accent=BLUE, value="0"):
        super().__init__(master, fg_color="white", corner_radius=12, border_width=1, border_color=BORDER)
        ctk.CTkFrame(self, width=5, height=1, fg_color=accent, corner_radius=3).pack(side="left", fill="y", padx=(10, 0), pady=12)
        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(side="left", fill="both", expand=True, padx=14, pady=12)
        label(inner, title, 12, color=MUTED, anchor="w").pack(fill="x")
        self.value_label = label(inner, value, 22, "bold", anchor="w")
        self.value_label.pack(fill="x")

    def set(self, value):
        self.value_label.configure(text=value)


class Page(ctk.CTkFrame):
    """Kerangka halaman: judul + area isi (`self.body`). Subkelas menimpa refresh()."""

    def __init__(self, master, app, title, subtitle=""):
        super().__init__(master, fg_color=BG, corner_radius=0)
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 12))
        head.grid_columnconfigure(0, weight=1)
        titles = ctk.CTkFrame(head, fg_color="transparent")
        titles.grid(row=0, column=0, sticky="w")
        label(titles, title, 24, "bold", anchor="w").pack(anchor="w")
        if subtitle:
            label(titles, subtitle, 13, color=MUTED, anchor="w").pack(anchor="w")
        self.header_right = ctk.CTkFrame(head, fg_color="transparent", width=0, height=0)
        self.header_right.grid(row=0, column=1, sticky="e")
        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.grid(row=1, column=0, sticky="nsew", padx=24, pady=(0, 20))

    def refresh(self):
        """Dipanggil setiap halaman dibuka agar data selalu terbaru."""


class DataTable(ctk.CTkFrame):
    """Tabel bergaris zebra berbasis ttk.Treeview.

    columns: list (id, judul, lebar, anchor['w'|'center'|'e']).
    Baris: dict {"iid": ..., "values": (...), "tag": 'low'|'empty'|None}.
    """

    def __init__(self, master, columns, height=10):
        super().__init__(master, fg_color="white", corner_radius=8, border_width=1, border_color=BORDER)
        self.tree = ttk.Treeview(
            self, columns=[c[0] for c in columns], show="headings",
            style="POS.Treeview", height=height, selectmode="browse",
        )
        self._columns = columns
        for cid, text, _weight, anchor in columns:
            self.tree.heading(cid, text=text, anchor=anchor)
            # lebar awal kecil agar tabel tidak memaksa panel melebar; lebar asli dihitung di _fit_columns
            self.tree.column(cid, width=45, minwidth=30, anchor=anchor, stretch=False)
        self.tree.bind("<Configure>", self._fit_columns)
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self.tree.grid(row=0, column=0, sticky="nsew", padx=(1, 0), pady=1)
        scroll.grid(row=0, column=1, sticky="ns", pady=1, padx=(0, 1))
        self.tree.tag_configure("even", background="white")
        self.tree.tag_configure("odd", background="#F8FAFC")
        self.tree.tag_configure("low", background="#FFF7ED", foreground="#C2410C")
        self.tree.tag_configure("empty", background="#FEF2F2", foreground="#B91C1C")

    def _fit_columns(self, event):
        """Bagi lebar tabel ke semua kolom sesuai bobot (lebar yang diberikan saat dibuat)."""
        total = sum(c[2] for c in self._columns)
        available = max(event.width - 4, 40 * len(self._columns))
        for cid, _text, weight, _anchor in self._columns:
            self.tree.column(cid, width=max(36, int(available * weight / total)))

    def set_rows(self, rows):
        self.tree.delete(*self.tree.get_children())
        for i, row in enumerate(rows):
            tag = row.get("tag") or ("odd" if i % 2 else "even")
            self.tree.insert("", "end", iid=str(row["iid"]), values=row["values"], tags=(tag,))

    def selected_id(self):
        selection = self.tree.selection()
        return selection[0] if selection else None

    def select(self, iid):
        iid = str(iid)
        if self.tree.exists(iid):
            self.tree.selection_set(iid)
            self.tree.focus(iid)
            self.tree.see(iid)

    def set_heading(self, column_id, text):
        self.tree.heading(column_id, text=text)

    def on_select(self, callback):
        self.tree.bind("<<TreeviewSelect>>", lambda _e: callback())

    def on_double_click(self, callback):
        self.tree.bind("<Double-1>", lambda _e: callback())


class BarChart(tk.Canvas):
    """Grafik batang sederhana (label, nilai) yang menyesuaikan ukuran panel."""

    def __init__(self, master):
        super().__init__(master, bg="white", highlightthickness=0, height=160)
        self.data = []
        self.bind("<Configure>", lambda _e: self.redraw())

    def set_data(self, data):
        self.data = list(data)
        self.redraw()

    def redraw(self):
        self.delete("all")
        width, height = self.winfo_width(), self.winfo_height()
        if width < 80 or height < 80 or not self.data:
            return
        pad_x, pad_top, pad_bottom = 12, 26, 26
        peak = max(v for _, v in self.data) or 1
        slot = (width - 2 * pad_x) / len(self.data)
        bar_w = min(54, slot * 0.55)
        base = height - pad_bottom
        self.create_line(pad_x, base, width - pad_x, base, fill=BORDER)
        for i, (name, value) in enumerate(self.data):
            cx = pad_x + slot * (i + 0.5)
            top = base - (base - pad_top) * value / peak
            if value > 0:
                self.create_rectangle(cx - bar_w / 2, top, cx + bar_w / 2, base, fill=BLUE, outline="")
                self.create_text(cx, top - 10, text=short_rupiah(value), fill=NAVY, font=(FONT_FAMILY, 9, "bold"))
            else:
                self.create_line(cx - bar_w / 2, base - 1, cx + bar_w / 2, base - 1, fill="#CBD5E1", width=2)
            self.create_text(cx, base + 13, text=name, fill=MUTED, font=(FONT_FAMILY, 9))


class BaseDialog(ctk.CTkToplevel):
    """Jendela dialog modal yang dipusatkan terhadap jendela utama."""

    def __init__(self, master, title, width, height):
        super().__init__(master)
        self.title(title)
        self.configure(fg_color=BG)
        self.resizable(False, False)
        root = master.winfo_toplevel()
        self.transient(root)
        root.update_idletasks()
        x = root.winfo_rootx() + max(0, (root.winfo_width() - width) // 2)
        y = root.winfo_rooty() + max(0, (root.winfo_height() - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.after(150, self._activate)

    def _activate(self):
        try:
            self.lift()
            self.focus_force()
            self.grab_set()
        except tk.TclError:
            pass

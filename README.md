# POS SEMBAKO

Aplikasi kasir desktop untuk UMKM toko sembako — Python, CustomTkinter, SQLite.

## Menjalankan (Windows)
1. Pasang Python 3.10+ (centang "Add Python to PATH"; tkinter sudah termasuk).
2. Di folder proyek: `pip install -r requirements.txt`
3. Jalankan: `python main.py`

Database `database/pos_sembako.db` dibuat otomatis berisi 52 produk dummy (6 kategori).

## Akun bawaan
| Username | Password | Peran |
|---|---|---|
| admin | admin123 | Administrator (semua menu) |
| kasir | kasir123 | Kasir (Dashboard, Kasir, Riwayat, Pengaturan akun) |

Ganti password di menu **Pengaturan**. Password disimpan sebagai hash PBKDF2.

## Pengujian
`python -m unittest discover -s tests -v` (memakai database sementara).

## Struktur
- `main.py` — jendela utama, sidebar, navigasi
- `database.py` — skema SQLite, data awal, transaksi database
- `modules/` — halaman (login, dashboard, produk, kasir, riwayat, laporan, pengaturan)
- `services/` — logika bisnis (auth, produk, transaksi, struk, laporan, pengaturan)
- `receipts/`, `reports/` — hasil PDF; `assets/` — logo

"""Pengujian logika bisnis POS SEMBAKO (tanpa GUI).

Jalankan dari folder proyek:  python -m unittest discover -s tests -v
Pengujian memakai database sementara, jadi data asli tidak tersentuh.
"""
import os
import sys
import tempfile
import unittest
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import database  # noqa: E402
from services import (  # noqa: E402
    auth_service, product_service, receipt_service, report_service,
    settings_service, transaction_service,
)


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        database.DB_PATH = os.path.join(self.tmp.name, "test.db")
        database.init_db()
        auth_service.ensure_default_users()
        self.admin = auth_service.login("admin", "admin123")

    def tearDown(self):
        self.tmp.cleanup()

    def _product(self, code):
        return next(p for p in product_service.list_products(code) if p["product_code"] == code)

    # --- Login ---
    def test_login_benar_dan_salah(self):
        self.assertIsNotNone(self.admin)
        self.assertEqual(self.admin["role"], "admin")
        self.assertIsNone(auth_service.login("admin", "salah"))
        self.assertIsNone(auth_service.login("tidakada", "admin123"))
        self.assertIsNone(auth_service.login("", ""))

    def test_password_tersimpan_sebagai_hash(self):
        with database.db_connection() as conn:
            stored = conn.execute("SELECT password_hash FROM users WHERE username='admin'").fetchone()[0]
        self.assertNotIn("admin123", stored)
        self.assertTrue(stored.startswith("pbkdf2_sha256$"))

    def test_ubah_password(self):
        with self.assertRaises(auth_service.AuthError):
            auth_service.change_password(self.admin["user_id"], "salah", "baru123", "baru123")
        auth_service.change_password(self.admin["user_id"], "admin123", "baru123", "baru123")
        self.assertIsNone(auth_service.login("admin", "admin123"))
        self.assertIsNotNone(auth_service.login("admin", "baru123"))

    # --- Data awal ---
    def test_data_awal(self):
        self.assertGreaterEqual(product_service.count_products(), 50)
        self.assertEqual(product_service.count_categories(), 6)
        per_kategori = {}
        for p in product_service.list_products():
            per_kategori[p["category_name"]] = per_kategori.get(p["category_name"], 0) + 1
        self.assertEqual(sorted(per_kategori.values()), [8, 8, 8, 9, 9, 10])

    # --- CRUD produk ---
    def test_crud_produk(self):
        cat = product_service.list_categories()[0]["category_id"]
        data = {"product_code": "tst-01", "product_name": "Produk Uji", "category_id": cat,
                "unit": "pcs", "selling_price": "Rp 5.000", "stock": "10", "minimum_stock": "2"}
        pid = product_service.add_product(data)
        self.assertEqual(product_service.get_product(pid)["product_code"], "TST-01")
        with self.assertRaises(product_service.ProductError):
            product_service.add_product(data)  # kode ganda
        data["product_name"] = "Produk Uji Baru"
        data["selling_price"] = "6000"
        product_service.update_product(pid, data)
        self.assertEqual(product_service.get_product(pid)["selling_price"], 6000)
        self.assertEqual(len(product_service.list_products("uji baru")), 1)
        product_service.delete_product(pid)
        self.assertIsNone(product_service.get_product(pid))

    def test_validasi_produk(self):
        cat = product_service.list_categories()[0]["category_id"]
        base = {"product_code": "X1", "product_name": "X", "category_id": cat, "unit": "pcs",
                "selling_price": "1000", "stock": "1", "minimum_stock": "0"}
        for field, value in [("selling_price", "0"), ("selling_price", "abc"), ("stock", "-1"),
                             ("product_name", " "), ("unit", "")]:
            with self.assertRaises(product_service.ProductError, msg=f"{field}={value!r}"):
                product_service.add_product({**base, field: value})

    # --- Checkout ---
    def test_checkout_berhasil_mengurangi_stok(self):
        p = self._product("MI-001")
        before = p["stock"]
        res = transaction_service.checkout(
            self.admin["user_id"], [{"product_id": p["product_id"], "quantity": 3}], 20000)
        self.assertEqual(res["total"], 3 * p["selling_price"])
        self.assertEqual(res["change"], 20000 - res["total"])
        self.assertEqual(self._product("MI-001")["stock"], before - 3)
        self.assertRegex(res["invoice_number"], r"^INV-\d{8}-0001$")
        res2 = transaction_service.checkout(
            self.admin["user_id"], [{"product_id": p["product_id"], "quantity": 1}], 5000)
        self.assertTrue(res2["invoice_number"].endswith("-0002"))

    def test_pembayaran_kurang_ditolak_dan_stok_utuh(self):
        p = self._product("MI-001")
        with self.assertRaises(transaction_service.TransactionError):
            transaction_service.checkout(
                self.admin["user_id"], [{"product_id": p["product_id"], "quantity": 2}], 1000)
        self.assertEqual(self._product("MI-001")["stock"], p["stock"])
        self.assertEqual(transaction_service.sales_summary()["count"], 0)

    def test_stok_tidak_cukup_ditolak_dan_rollback_penuh(self):
        a, b = self._product("MI-001"), self._product("MI-007")  # MI-007 stok 7
        with self.assertRaises(transaction_service.TransactionError):
            transaction_service.checkout(
                self.admin["user_id"],
                [{"product_id": a["product_id"], "quantity": 2},
                 {"product_id": b["product_id"], "quantity": 999}], 10**9)
        self.assertEqual(self._product("MI-001")["stock"], a["stock"])  # item pertama tidak berkurang
        self.assertEqual(self._product("MI-007")["stock"], b["stock"])
        self.assertEqual(transaction_service.sales_summary()["count"], 0)

    def test_keranjang_kosong_dan_jumlah_nol(self):
        p = self._product("MI-001")
        with self.assertRaises(transaction_service.TransactionError):
            transaction_service.checkout(self.admin["user_id"], [], 1000)
        with self.assertRaises(transaction_service.TransactionError):
            transaction_service.checkout(
                self.admin["user_id"], [{"product_id": p["product_id"], "quantity": 0}], 1000)

    def test_jumlah_desimal_untuk_barang_timbangan(self):
        p = self._product("BP-004")  # gula per kg, Rp 17.500
        res = transaction_service.checkout(
            self.admin["user_id"], [{"product_id": p["product_id"], "quantity": 2.5}], 50000)
        self.assertEqual(res["total"], 43750)
        self.assertAlmostEqual(self._product("BP-004")["stock"], p["stock"] - 2.5)

    # --- Snapshot riwayat ---
    def test_snapshot_harga_dan_riwayat_tetap_setelah_produk_berubah_atau_dihapus(self):
        p = self._product("MI-001")
        res = transaction_service.checkout(
            self.admin["user_id"], [{"product_id": p["product_id"], "quantity": 2}], 10000)
        data = {"product_code": p["product_code"], "product_name": "Nama Baru",
                "category_id": p["category_id"], "unit": p["unit"], "selling_price": 9999,
                "stock": p["stock"], "minimum_stock": p["minimum_stock"]}
        product_service.update_product(p["product_id"], data)
        sale = transaction_service.get_sale(res["sale_id"])
        self.assertEqual(sale["items"][0]["product_name"], p["product_name"])
        self.assertEqual(sale["items"][0]["unit_price"], p["selling_price"])
        product_service.delete_product(p["product_id"])
        sale = transaction_service.get_sale(res["sale_id"])
        self.assertEqual(sale["items"][0]["product_name"], p["product_name"])
        self.assertEqual(sale["total_amount"], res["total"])

    # --- Struk ---
    def test_struk_teks_dan_pdf(self):
        settings_service.save_store("Toko Uji", "Jl. Uji 1", "0811")
        p = self._product("MI-001")
        res = transaction_service.checkout(
            self.admin["user_id"], [{"product_id": p["product_id"], "quantity": 2}], 10000)
        text = receipt_service.build_receipt_text(receipt_service.get_receipt_data(res["sale_id"]))
        for expected in ("TOKO UJI", res["invoice_number"], self.admin["full_name"], p["product_name"], "TOTAL", "KEMBALI"):
            self.assertIn(expected, text)
        self.assertTrue(all(len(line) <= receipt_service.RECEIPT_WIDTH for line in text.splitlines()))
        path = receipt_service.save_receipt_pdf(res["sale_id"], os.path.join(self.tmp.name, "s.pdf"))
        with open(path, "rb") as f:
            self.assertTrue(f.read(5).startswith(b"%PDF"))

    # --- Riwayat, dashboard, laporan ---
    def test_riwayat_dashboard_laporan_sesuai_database(self):
        p, q = self._product("MI-001"), self._product("MB-001")
        r1 = transaction_service.checkout(self.admin["user_id"], [{"product_id": p["product_id"], "quantity": 2}], 10000)
        r2 = transaction_service.checkout(self.admin["user_id"], [{"product_id": q["product_id"], "quantity": 1}], 20000)
        expected = r1["total"] + r2["total"]

        today = date.today().isoformat()
        self.assertEqual(len(transaction_service.list_sales(date_from=today, date_to=today)), 2)
        self.assertEqual(len(transaction_service.list_sales(search=r1["invoice_number"])), 1)
        self.assertEqual(transaction_service.today_summary(), {"count": 2, "total": expected})
        self.assertEqual(transaction_service.sales_last_days(7)[-1], (date.today(), expected))

        for mode, kw in [("Harian", {"day": today}),
                         ("Bulanan", {"month": date.today().month, "year": date.today().year}),
                         ("Tahunan", {"year": date.today().year}),
                         ("Rentang Tanggal", {"start": today, "end": today})]:
            rep = report_service.build_report(report_service.resolve_period(mode, **kw))
            self.assertEqual((rep["count"], rep["total"]), (2, expected), mode)
            self.assertEqual(sum(r[2] for r in rep["rows"]), expected, mode)
        out = report_service.export_pdf(rep, os.path.join(self.tmp.name, "lap.pdf"))
        with open(out, "rb") as f:
            self.assertTrue(f.read(5).startswith(b"%PDF"))

    def test_laporan_periode_kosong_dan_input_salah(self):
        rep = report_service.build_report(report_service.resolve_period("Harian", day="2020-01-01"))
        self.assertEqual((rep["count"], rep["total"], rep["rows"]), (0, 0, []))
        report_service.export_pdf(rep, os.path.join(self.tmp.name, "kosong.pdf"))
        with self.assertRaises(report_service.ReportError):
            report_service.resolve_period("Harian", day="bukan tanggal")
        with self.assertRaises(report_service.ReportError):
            report_service.resolve_period("Rentang Tanggal", start="2026-12-31", end="2026-01-01")
        with self.assertRaises(report_service.ReportError):
            report_service.resolve_period("Tahunan", year="abc")

    # --- Pengaturan & pengguna ---
    def test_pengaturan_toko_dan_pengguna(self):
        settings_service.save_store("Toko Baru", "Alamat", "08")
        self.assertEqual(settings_service.get_store()["store_name"], "Toko Baru")
        with self.assertRaises(settings_service.SettingsError):
            settings_service.save_store("  ", "", "")
        auth_service.add_user("budi", "Budi", "rahasia1", "kasir")
        with self.assertRaises(auth_service.AuthError):
            auth_service.add_user("budi", "Budi 2", "rahasia1", "kasir")
        budi = auth_service.login("budi", "rahasia1")
        self.assertEqual(budi["role"], "kasir")
        with self.assertRaises(auth_service.AuthError):
            auth_service.delete_user(self.admin["user_id"], self.admin["user_id"])
        auth_service.delete_user(budi["user_id"], self.admin["user_id"])
        self.assertIsNone(auth_service.login("budi", "rahasia1"))


if __name__ == "__main__":
    unittest.main()

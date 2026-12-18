"""Identitas toko (dipakai otomatis pada struk dan laporan)."""
from database import DEFAULT_STORE, db_connection


class SettingsError(Exception):
    """Kesalahan validasi pengaturan."""


def get_store():
    with db_connection() as conn:
        row = conn.execute(
            "SELECT store_name, store_address, store_phone FROM store_settings WHERE setting_id = 1"
        ).fetchone()
    if row is None:
        return {"store_name": DEFAULT_STORE[0], "store_address": DEFAULT_STORE[1], "store_phone": DEFAULT_STORE[2]}
    return dict(row)


def save_store(name, address, phone):
    name = (name or "").strip()
    if not name:
        raise SettingsError("Nama toko tidak boleh kosong.")
    with db_connection(write=True) as conn:
        conn.execute(
            "INSERT INTO store_settings (setting_id, store_name, store_address, store_phone) "
            "VALUES (1, ?, ?, ?) ON CONFLICT(setting_id) DO UPDATE SET "
            "store_name = excluded.store_name, store_address = excluded.store_address, "
            "store_phone = excluded.store_phone",
            (name, (address or "").strip(), (phone or "").strip()),
        )

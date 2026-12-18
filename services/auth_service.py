"""Autentikasi dan pengelolaan akun pengguna."""
import hashlib
import hmac
import os

from database import db_connection

ITERATIONS = 200_000
DEFAULT_ADMIN = ("admin", "admin123", "Pemilik Toko", "admin")
DEFAULT_KASIR = ("kasir", "kasir123", "Kasir Toko", "kasir")


class AuthError(Exception):
    """Kesalahan validasi akun yang aman ditampilkan ke pengguna."""


def hash_password(password):
    """PBKDF2-HMAC-SHA256 dengan salt acak. Format: algo$iterasi$salt$hash."""
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password, stored):
    try:
        _algo, iterations, salt_hex, hash_hex = stored.split("$")
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations)
        )
        return hmac.compare_digest(digest.hex(), hash_hex)
    except (ValueError, AttributeError):
        return False


def ensure_default_users():
    """Buat akun admin (dan satu kasir contoh) pada pemakaian pertama."""
    with db_connection(write=True) as conn:
        if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            for username, password, full_name, role in (DEFAULT_ADMIN, DEFAULT_KASIR):
                conn.execute(
                    "INSERT INTO users (username, password_hash, full_name, role) VALUES (?, ?, ?, ?)",
                    (username, hash_password(password), full_name, role),
                )


def login(username, password):
    """Kembalikan dict pengguna bila kredensial benar, selain itu None."""
    username = (username or "").strip().lower()
    if not username or not password:
        return None
    with db_connection() as conn:
        row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    if row and verify_password(password, row["password_hash"]):
        return {k: row[k] for k in ("user_id", "username", "full_name", "role")}
    return None


def default_admin_active():
    """True bila akun admin masih memakai password bawaan."""
    with db_connection() as conn:
        row = conn.execute("SELECT password_hash FROM users WHERE username = ?", (DEFAULT_ADMIN[0],)).fetchone()
    return bool(row and verify_password(DEFAULT_ADMIN[1], row["password_hash"]))


def update_full_name(user_id, full_name):
    full_name = (full_name or "").strip()
    if not full_name:
        raise AuthError("Nama lengkap tidak boleh kosong.")
    with db_connection(write=True) as conn:
        conn.execute("UPDATE users SET full_name = ? WHERE user_id = ?", (full_name, user_id))
    return full_name


def change_password(user_id, old_password, new_password, confirm_password):
    if len(new_password or "") < 6:
        raise AuthError("Password baru minimal 6 karakter.")
    if new_password != confirm_password:
        raise AuthError("Konfirmasi password tidak sama dengan password baru.")
    with db_connection(write=True) as conn:
        row = conn.execute("SELECT password_hash FROM users WHERE user_id = ?", (user_id,)).fetchone()
        if row is None or not verify_password(old_password or "", row["password_hash"]):
            raise AuthError("Password lama salah.")
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE user_id = ?",
            (hash_password(new_password), user_id),
        )


def list_users():
    with db_connection() as conn:
        rows = conn.execute(
            "SELECT user_id, username, full_name, role FROM users ORDER BY role, username"
        ).fetchall()
    return [dict(r) for r in rows]


def add_user(username, full_name, password, role):
    username = (username or "").strip().lower()
    full_name = (full_name or "").strip()
    if len(username) < 3 or " " in username:
        raise AuthError("Username minimal 3 karakter dan tidak boleh mengandung spasi.")
    if not full_name:
        raise AuthError("Nama lengkap tidak boleh kosong.")
    if len(password or "") < 6:
        raise AuthError("Password minimal 6 karakter.")
    if role not in ("admin", "kasir"):
        raise AuthError("Peran harus admin atau kasir.")
    try:
        with db_connection(write=True) as conn:
            conn.execute(
                "INSERT INTO users (username, password_hash, full_name, role) VALUES (?, ?, ?, ?)",
                (username, hash_password(password), full_name, role),
            )
    except Exception as exc:
        if "UNIQUE" in str(exc):
            raise AuthError(f"Username '{username}' sudah digunakan.") from None
        raise


def delete_user(user_id, current_user_id):
    if user_id == current_user_id:
        raise AuthError("Akun yang sedang digunakan tidak dapat dihapus.")
    with db_connection(write=True) as conn:
        row = conn.execute("SELECT role, username FROM users WHERE user_id = ?", (user_id,)).fetchone()
        if row is None:
            raise AuthError("Pengguna tidak ditemukan.")
        if conn.execute("SELECT COUNT(*) FROM sales WHERE user_id = ?", (user_id,)).fetchone()[0] > 0:
            raise AuthError("Pengguna ini sudah menangani transaksi sehingga tidak dapat dihapus.")
        if row["role"] == "admin":
            admins = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'").fetchone()[0]
            if admins <= 1:
                raise AuthError("Minimal harus ada satu akun administrator.")
        conn.execute("DELETE FROM users WHERE user_id = ?", (user_id,))

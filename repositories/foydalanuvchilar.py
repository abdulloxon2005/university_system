"""REPOSITORY: foydalanuvchilar (admin, o'qituvchi, talaba). Faqat SQL."""
from data.database import get_connection


def login_boyicha(login):
    with get_connection() as c:
        r = c.execute("SELECT * FROM users WHERE login = ?", (login,)).fetchone()
        return dict(r) if r else None


def id_boyicha(user_id):
    with get_connection() as c:
        r = c.execute(
            "SELECT u.*, g.nomi AS guruh FROM users u LEFT JOIN guruhlar g ON g.id = u.guruh_id WHERE u.id = ?",
            (user_id,),
        ).fetchone()
        return dict(r) if r else None


def royxat():
    with get_connection() as c:
        rows = c.execute(
            "SELECT u.id, u.login, u.ism, u.rol, g.nomi AS guruh FROM users u "
            "LEFT JOIN guruhlar g ON g.id = u.guruh_id ORDER BY u.rol, g.nomi, u.ism"
        ).fetchall()
        return [dict(r) for r in rows]


def oqituvchilar():
    with get_connection() as c:
        rows = c.execute("SELECT id, ism FROM users WHERE rol = 'oqituvchi' ORDER BY ism").fetchall()
        return [dict(r) for r in rows]


def guruh_talabalari(guruh_id):
    with get_connection() as c:
        rows = c.execute(
            "SELECT id, ism FROM users WHERE rol = 'talaba' AND guruh_id = ? ORDER BY ism", (guruh_id,)
        ).fetchall()
        return [dict(r) for r in rows]


def qoshish(login, parol_hash, ism, rol, guruh_id):
    with get_connection() as c:
        return c.execute(
            "INSERT INTO users (login, parol_hash, ism, rol, guruh_id) VALUES (?, ?, ?, ?, ?)",
            (login, parol_hash, ism, rol, guruh_id),
        ).lastrowid


def parol_yangilash(user_id, parol_hash):
    with get_connection() as c:
        c.execute("UPDATE users SET parol_hash = ? WHERE id = ?", (parol_hash, user_id))


def ochirish(user_id):
    with get_connection() as c:
        c.execute("DELETE FROM users WHERE id = ?", (user_id,))


def sanoq():
    with get_connection() as c:
        rows = c.execute("SELECT rol, COUNT(*) AS n FROM users GROUP BY rol").fetchall()
        return {r["rol"]: r["n"] for r in rows}

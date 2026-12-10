"""REPOSITORY: guruhlar, fanlar va dars jadvali. Faqat SQL."""
from data.database import get_connection

_DARS_SELECT = (
    "SELECT d.id, d.kun, d.vaqt, d.xona, d.guruh_id, d.fan_id, f.nomi AS fan, g.nomi AS guruh, "
    "f.oqituvchi_id, u.ism AS oqituvchi FROM darslar d "
    "JOIN fanlar f ON f.id = d.fan_id JOIN guruhlar g ON g.id = d.guruh_id "
    "LEFT JOIN users u ON u.id = f.oqituvchi_id "
)


def _rows(sql, params=()):
    with get_connection() as c:
        return [dict(r) for r in c.execute(sql, params).fetchall()]


# --- Guruhlar ---
def guruhlar():
    return _rows(
        "SELECT g.id, g.nomi, (SELECT COUNT(*) FROM users u WHERE u.guruh_id = g.id AND u.rol = 'talaba') AS talabalar "
        "FROM guruhlar g ORDER BY g.nomi"
    )


def guruh_qoshish(nomi):
    with get_connection() as c:
        c.execute("INSERT INTO guruhlar (nomi) VALUES (?)", (nomi,))


def guruh_ochirish(guruh_id):
    with get_connection() as c:
        c.execute("DELETE FROM guruhlar WHERE id = ?", (guruh_id,))


def guruh_bormi(nomi):
    with get_connection() as c:
        return c.execute("SELECT 1 FROM guruhlar WHERE nomi = ?", (nomi,)).fetchone() is not None


# --- Fanlar ---
def fanlar():
    return _rows(
        "SELECT f.id, f.nomi, f.kredit, f.oqituvchi_id, u.ism AS oqituvchi FROM fanlar f "
        "LEFT JOIN users u ON u.id = f.oqituvchi_id ORDER BY f.nomi"
    )


def fan_topish(fan_id):
    r = _rows("SELECT * FROM fanlar WHERE id = ?", (fan_id,))
    return r[0] if r else None


def fan_qoshish(nomi, kredit, oqituvchi_id):
    with get_connection() as c:
        c.execute("INSERT INTO fanlar (nomi, kredit, oqituvchi_id) VALUES (?, ?, ?)", (nomi, kredit, oqituvchi_id))


def fan_ochirish(fan_id):
    with get_connection() as c:
        c.execute("DELETE FROM fanlar WHERE id = ?", (fan_id,))


def guruh_fanlari(guruh_id):
    return _rows(
        "SELECT DISTINCT f.id, f.nomi, f.kredit, u.ism AS oqituvchi FROM darslar d "
        "JOIN fanlar f ON f.id = d.fan_id LEFT JOIN users u ON u.id = f.oqituvchi_id "
        "WHERE d.guruh_id = ? ORDER BY f.nomi",
        (guruh_id,),
    )


def oqituvchi_fan_guruhlari(oqituvchi_id):
    return _rows(
        "SELECT DISTINCT f.id AS fan_id, f.nomi AS fan, g.id AS guruh_id, g.nomi AS guruh FROM darslar d "
        "JOIN fanlar f ON f.id = d.fan_id JOIN guruhlar g ON g.id = d.guruh_id "
        "WHERE f.oqituvchi_id = ? ORDER BY f.nomi, g.nomi",
        (oqituvchi_id,),
    )


# --- Dars jadvali ---
def guruh_darslari(guruh_id):
    return _rows(_DARS_SELECT + "WHERE d.guruh_id = ? ORDER BY d.kun, d.vaqt", (guruh_id,))


def oqituvchi_darslari(oqituvchi_id):
    return _rows(_DARS_SELECT + "WHERE f.oqituvchi_id = ? ORDER BY d.kun, d.vaqt", (oqituvchi_id,))


def dars_topish(dars_id):
    r = _rows(_DARS_SELECT + "WHERE d.id = ?", (dars_id,))
    return r[0] if r else None


def dars_qoshish(guruh_id, fan_id, kun, vaqt, xona):
    with get_connection() as c:
        c.execute(
            "INSERT INTO darslar (guruh_id, fan_id, kun, vaqt, xona) VALUES (?, ?, ?, ?, ?)",
            (guruh_id, fan_id, kun, vaqt, xona),
        )


def dars_ochirish(dars_id):
    with get_connection() as c:
        c.execute("DELETE FROM darslar WHERE id = ?", (dars_id,))


def band_vaqtmi(guruh_id, kun, vaqt):
    with get_connection() as c:
        return c.execute(
            "SELECT 1 FROM darslar WHERE guruh_id = ? AND kun = ? AND vaqt = ?", (guruh_id, kun, vaqt)
        ).fetchone() is not None


def sanoq():
    with get_connection() as c:
        return {
            "guruhlar": c.execute("SELECT COUNT(*) FROM guruhlar").fetchone()[0],
            "fanlar": c.execute("SELECT COUNT(*) FROM fanlar").fetchone()[0],
            "darslar": c.execute("SELECT COUNT(*) FROM darslar").fetchone()[0],
        }

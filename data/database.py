"""
MA'LUMOTLAR QATLAMI
Bazaga ulanish, jadvallarni yaratish va birinchi ishga tushirishda namunaviy ma'lumot.
"""
import sqlite3
from datetime import date, timedelta
from pathlib import Path

from werkzeug.security import generate_password_hash

import os

# Serverda UNIV_DB_PATH orqali bazani doimiy (volume) papkaga ko'rsatish mumkin.
DB_PATH = Path(os.environ.get("UNIV_DB_PATH") or Path(__file__).parent / "universitet.db")
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

PRODUCTION = os.environ.get("UNIV_REJIM", "").lower() == "production"

SCHEMA = """
CREATE TABLE IF NOT EXISTS guruhlar (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    nomi   TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS users (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    login      TEXT NOT NULL UNIQUE,
    parol_hash TEXT NOT NULL,
    ism        TEXT NOT NULL,
    rol        TEXT NOT NULL CHECK (rol IN ('admin', 'oqituvchi', 'talaba')),
    guruh_id   INTEGER REFERENCES guruhlar(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS fanlar (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    nomi          TEXT NOT NULL,
    kredit        INTEGER NOT NULL CHECK (kredit BETWEEN 1 AND 20),
    oqituvchi_id  INTEGER REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS darslar (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    guruh_id  INTEGER NOT NULL REFERENCES guruhlar(id) ON DELETE CASCADE,
    fan_id    INTEGER NOT NULL REFERENCES fanlar(id) ON DELETE CASCADE,
    kun       INTEGER NOT NULL CHECK (kun BETWEEN 1 AND 6),
    vaqt      TEXT NOT NULL,
    xona      TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS davomat (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    dars_id    INTEGER NOT NULL REFERENCES darslar(id) ON DELETE CASCADE,
    talaba_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    sana       TEXT NOT NULL,
    holat      TEXT NOT NULL CHECK (holat IN ('keldi', 'kelmadi', 'sababli')),
    UNIQUE (dars_id, talaba_id, sana)
);

CREATE TABLE IF NOT EXISTS baholar (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    talaba_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    fan_id     INTEGER NOT NULL REFERENCES fanlar(id) ON DELETE CASCADE,
    turi       TEXT NOT NULL CHECK (turi IN ('joriy', 'oraliq', 'yakuniy')),
    ball       INTEGER NOT NULL CHECK (ball BETWEEN 0 AND 100),
    UNIQUE (talaba_id, fan_id, turi)
);

CREATE TABLE IF NOT EXISTS topshiriqlar (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    fan_id    INTEGER NOT NULL REFERENCES fanlar(id) ON DELETE CASCADE,
    guruh_id  INTEGER NOT NULL REFERENCES guruhlar(id) ON DELETE CASCADE,
    sarlavha  TEXT NOT NULL,
    tavsif    TEXT NOT NULL DEFAULT '',
    muddat    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS eslatmalar (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    talaba_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    matn       TEXT NOT NULL,
    muddat     TEXT NOT NULL,
    bajarildi  INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS hemis_kesh (
    user_id      INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    portal       TEXT NOT NULL,
    malumot      TEXT NOT NULL,
    yangilangan  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS bajarilgan (
    topshiriq_id  INTEGER NOT NULL REFERENCES topshiriqlar(id) ON DELETE CASCADE,
    talaba_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    PRIMARY KEY (topshiriq_id, talaba_id)
);
"""


def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_connection() as conn:
        if PRODUCTION:
            conn.execute("PRAGMA journal_mode = WAL")  # bir nechta worker uchun xavfsizroq
        conn.executescript(SCHEMA)
        if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            if PRODUCTION:
                _faqat_admin(conn)
            else:
                _namuna(conn)


def _faqat_admin(conn):
    """Productionda sinov ma'lumotsiz, faqat UNIV_ADMIN_PAROL bilan admin yaratadi."""
    parol = os.environ.get("UNIV_ADMIN_PAROL", "")
    if len(parol) < 8:
        raise RuntimeError("Productionda UNIV_ADMIN_PAROL (kamida 8 belgi) o'rnatilishi shart.")
    conn.execute(
        "INSERT INTO users (login, parol_hash, ism, rol, guruh_id) VALUES (?, ?, ?, 'admin', NULL)",
        (os.environ.get("UNIV_ADMIN_LOGIN", "admin"), generate_password_hash(parol), "Tizim administratori"),
    )


def _namuna(conn):
    """Birinchi ishga tushirishda sinov uchun ma'lumot qo'shadi."""
    h = generate_password_hash
    conn.executemany("INSERT INTO guruhlar (id, nomi) VALUES (?, ?)", [(1, "KI-21"), (2, "AT-22")])
    conn.executemany(
        "INSERT INTO users (id, login, parol_hash, ism, rol, guruh_id) VALUES (?, ?, ?, ?, ?, ?)",
        [
            (1, "admin", h("admin123"), "Tizim administratori", "admin", None),
            (2, "aliyev", h("12345"), "Aliyev Bahodir", "oqituvchi", None),
            (3, "nodira", h("12345"), "Karimova Nodira", "oqituvchi", None),
            (4, "dilnoza", h("12345"), "Dilnoza Karimova", "talaba", 1),
            (5, "jasur", h("12345"), "Jasur Toshmatov", "talaba", 1),
            (6, "madina", h("12345"), "Madina Aliyeva", "talaba", 2),
            (7, "sardor", h("12345"), "Sardor Rahimov", "talaba", 2),
        ],
    )
    conn.executemany(
        "INSERT INTO fanlar (id, nomi, kredit, oqituvchi_id) VALUES (?, ?, ?, ?)",
        [
            (1, "Ma'lumotlar bazasi", 6, 2),
            (2, "Algoritmlar", 6, 3),
            (3, "Dasturiy arxitektura", 5, 2),
            (4, "Web dasturlash", 4, 3),
        ],
    )
    conn.executemany(
        "INSERT INTO darslar (guruh_id, fan_id, kun, vaqt, xona) VALUES (?, ?, ?, ?, ?)",
        [
            (1, 1, 1, "08:30", "304"), (1, 2, 1, "10:00", "210"), (1, 3, 2, "08:30", "304"),
            (1, 4, 3, "10:00", "115"), (1, 1, 4, "08:30", "304"), (1, 2, 5, "13:00", "210"),
            (1, 3, 6, "10:00", "304"),
            (2, 4, 1, "13:00", "115"), (2, 1, 2, "10:00", "304"), (2, 2, 3, "08:30", "210"),
            (2, 3, 4, "13:00", "304"),
        ],
    )
    conn.executemany(
        "INSERT INTO baholar (talaba_id, fan_id, turi, ball) VALUES (?, ?, ?, ?)",
        [
            (4, 1, "joriy", 27), (4, 1, "oraliq", 18), (4, 1, "yakuniy", 44),
            (4, 2, "joriy", 24), (4, 2, "oraliq", 15), (4, 2, "yakuniy", 36),
            (4, 3, "joriy", 28), (4, 3, "oraliq", 17),
            (5, 1, "joriy", 20), (5, 1, "oraliq", 12), (5, 1, "yakuniy", 30),
            (5, 2, "joriy", 26), (5, 2, "oraliq", 16), (5, 2, "yakuniy", 40),
            (6, 1, "joriy", 25), (6, 1, "oraliq", 19), (7, 1, "joriy", 18),
        ],
    )
    # O'tgan 2 haftadagi davomat
    bugun = date.today()
    darslar = conn.execute("SELECT id, guruh_id, kun FROM darslar").fetchall()
    talabalar = conn.execute("SELECT id, guruh_id FROM users WHERE rol = 'talaba'").fetchall()
    for d in darslar:
        for hafta in (1, 2):
            farq = (bugun.isoweekday() - d["kun"]) % 7 or 7  # bugundan oldingi eng yaqin dars kuni
            sana = bugun - timedelta(days=farq + 7 * (hafta - 1))
            for t in talabalar:
                if t["guruh_id"] != d["guruh_id"]:
                    continue
                holat = "kelmadi" if (t["id"] + d["id"] + hafta) % 7 == 0 else "keldi"
                conn.execute(
                    "INSERT INTO davomat (dars_id, talaba_id, sana, holat) VALUES (?, ?, ?, ?)",
                    (d["id"], t["id"], sana.isoformat(), holat),
                )
    conn.executemany(
        "INSERT INTO topshiriqlar (fan_id, guruh_id, sarlavha, tavsif, muddat) VALUES (?, ?, ?, ?, ?)",
        [
            (3, 1, "C4 kontekst diagrammasi", "Kutubxona tizimi uchun draw.io'da chizing.", (bugun + timedelta(days=1)).isoformat()),
            (1, 1, "ER-diagramma", "Universitet bazasi uchun 6 ta jadval.", (bugun + timedelta(days=4)).isoformat()),
            (2, 1, "Saralash algoritmlari", "Bubble va Quick sort'ni solishtiring.", (bugun + timedelta(days=9)).isoformat()),
            (4, 1, "HTML forma", "Ro'yxatdan o'tish formasini yarating.", (bugun - timedelta(days=2)).isoformat()),
            (1, 2, "SQL so'rovlar", "10 ta SELECT so'rov yozing.", (bugun + timedelta(days=3)).isoformat()),
        ],
    )
    conn.execute("INSERT INTO bajarilgan (topshiriq_id, talaba_id) VALUES (4, 4)")
    conn.executemany(
        "INSERT INTO eslatmalar (talaba_id, matn, muddat) VALUES (?, ?, ?)",
        [
            (4, "Kutubxonaga kitob qaytarish", (bugun + timedelta(days=2)).isoformat()),
            (4, "Kontrakt to'lovining 2-qismi", (bugun + timedelta(days=12)).isoformat()),
        ],
    )

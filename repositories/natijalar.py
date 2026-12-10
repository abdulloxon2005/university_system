"""REPOSITORY: davomat, baholar va topshiriqlar. Faqat SQL."""
from data.database import get_connection


def _rows(sql, params=()):
    with get_connection() as c:
        return [dict(r) for r in c.execute(sql, params).fetchall()]


# --- Davomat ---
def davomat_saqlash(dars_id, talaba_id, sana, holat):
    with get_connection() as c:
        c.execute(
            "INSERT INTO davomat (dars_id, talaba_id, sana, holat) VALUES (?, ?, ?, ?) "
            "ON CONFLICT (dars_id, talaba_id, sana) DO UPDATE SET holat = excluded.holat",
            (dars_id, talaba_id, sana, holat),
        )


def dars_davomati(dars_id, sana):
    rows = _rows("SELECT talaba_id, holat FROM davomat WHERE dars_id = ? AND sana = ?", (dars_id, sana))
    return {r["talaba_id"]: r["holat"] for r in rows}


def talaba_davomati(talaba_id):
    """Har bir fan bo'yicha: jami, keldi, kelmadi, sababli."""
    return _rows(
        "SELECT f.id AS fan_id, f.nomi AS fan, COUNT(*) AS jami, "
        "SUM(dv.holat = 'keldi') AS keldi, SUM(dv.holat = 'kelmadi') AS kelmadi, "
        "SUM(dv.holat = 'sababli') AS sababli "
        "FROM davomat dv JOIN darslar d ON d.id = dv.dars_id JOIN fanlar f ON f.id = d.fan_id "
        "WHERE dv.talaba_id = ? GROUP BY f.id ORDER BY f.nomi",
        (talaba_id,),
    )


def talaba_qoldirgan_kunlar(talaba_id, limit=10):
    return _rows(
        "SELECT dv.sana, dv.holat, f.nomi AS fan FROM davomat dv JOIN darslar d ON d.id = dv.dars_id "
        "JOIN fanlar f ON f.id = d.fan_id WHERE dv.talaba_id = ? AND dv.holat != 'keldi' "
        "ORDER BY dv.sana DESC LIMIT ?",
        (talaba_id, limit),
    )


# --- Baholar ---
def baho_saqlash(talaba_id, fan_id, turi, ball):
    with get_connection() as c:
        c.execute(
            "INSERT INTO baholar (talaba_id, fan_id, turi, ball) VALUES (?, ?, ?, ?) "
            "ON CONFLICT (talaba_id, fan_id, turi) DO UPDATE SET ball = excluded.ball",
            (talaba_id, fan_id, turi, ball),
        )


def baho_ochirish(talaba_id, fan_id, turi):
    with get_connection() as c:
        c.execute("DELETE FROM baholar WHERE talaba_id = ? AND fan_id = ? AND turi = ?", (talaba_id, fan_id, turi))


def talaba_baholari(talaba_id):
    return _rows("SELECT fan_id, turi, ball FROM baholar WHERE talaba_id = ?", (talaba_id,))


def fan_baholari(fan_id, talaba_idlar):
    if not talaba_idlar:
        return []
    belgilar = ",".join("?" * len(talaba_idlar))
    return _rows(
        f"SELECT talaba_id, turi, ball FROM baholar WHERE fan_id = ? AND talaba_id IN ({belgilar})",
        (fan_id, *talaba_idlar),
    )


# --- Topshiriqlar ---
def guruh_topshiriqlari(guruh_id, talaba_id):
    return _rows(
        "SELECT t.*, f.nomi AS fan, EXISTS (SELECT 1 FROM bajarilgan b WHERE b.topshiriq_id = t.id AND b.talaba_id = ?) "
        "AS bajarildi FROM topshiriqlar t JOIN fanlar f ON f.id = t.fan_id WHERE t.guruh_id = ? ORDER BY t.muddat",
        (talaba_id, guruh_id),
    )


def oqituvchi_topshiriqlari(oqituvchi_id):
    return _rows(
        "SELECT t.*, f.nomi AS fan, g.nomi AS guruh, "
        "(SELECT COUNT(*) FROM bajarilgan b WHERE b.topshiriq_id = t.id) AS bajarganlar, "
        "(SELECT COUNT(*) FROM users u WHERE u.guruh_id = t.guruh_id AND u.rol = 'talaba') AS jami "
        "FROM topshiriqlar t JOIN fanlar f ON f.id = t.fan_id JOIN guruhlar g ON g.id = t.guruh_id "
        "WHERE f.oqituvchi_id = ? ORDER BY t.muddat DESC",
        (oqituvchi_id,),
    )


def topshiriq_topish(topshiriq_id):
    r = _rows(
        "SELECT t.*, f.oqituvchi_id FROM topshiriqlar t JOIN fanlar f ON f.id = t.fan_id WHERE t.id = ?",
        (topshiriq_id,),
    )
    return r[0] if r else None


def topshiriq_qoshish(fan_id, guruh_id, sarlavha, tavsif, muddat):
    with get_connection() as c:
        c.execute(
            "INSERT INTO topshiriqlar (fan_id, guruh_id, sarlavha, tavsif, muddat) VALUES (?, ?, ?, ?, ?)",
            (fan_id, guruh_id, sarlavha, tavsif, muddat),
        )


def topshiriq_ochirish(topshiriq_id):
    with get_connection() as c:
        c.execute("DELETE FROM topshiriqlar WHERE id = ?", (topshiriq_id,))


def bajarildi_belgisi(topshiriq_id, talaba_id, bajarildi):
    with get_connection() as c:
        if bajarildi:
            c.execute("INSERT OR IGNORE INTO bajarilgan (topshiriq_id, talaba_id) VALUES (?, ?)", (topshiriq_id, talaba_id))
        else:
            c.execute("DELETE FROM bajarilgan WHERE topshiriq_id = ? AND talaba_id = ?", (topshiriq_id, talaba_id))


# --- Davomat hisoboti (o'qituvchi uchun) ---
def guruh_davomat_statistikasi(fan_id, guruh_id):
    """Har bir talaba uchun shu fan bo'yicha davomat soni."""
    return _rows(
        "SELECT u.id, u.ism, COUNT(dv.id) AS jami, "
        "COALESCE(SUM(dv.holat = 'keldi'), 0) AS keldi, COALESCE(SUM(dv.holat = 'kelmadi'), 0) AS kelmadi, "
        "COALESCE(SUM(dv.holat = 'sababli'), 0) AS sababli "
        "FROM users u LEFT JOIN davomat dv ON dv.talaba_id = u.id "
        "AND dv.dars_id IN (SELECT id FROM darslar WHERE fan_id = ? AND guruh_id = ?) "
        "WHERE u.rol = 'talaba' AND u.guruh_id = ? GROUP BY u.id ORDER BY u.ism",
        (fan_id, guruh_id, guruh_id),
    )


def guruh_davomat_jurnali(fan_id, guruh_id):
    """Sana bo'yicha batafsil yozuvlar: Excel jurnali uchun."""
    return _rows(
        "SELECT dv.sana, d.vaqt, dv.talaba_id, dv.holat FROM davomat dv JOIN darslar d ON d.id = dv.dars_id "
        "WHERE d.fan_id = ? AND d.guruh_id = ? ORDER BY dv.sana, d.vaqt",
        (fan_id, guruh_id),
    )


# --- Shaxsiy eslatmalar (talaba uchun) ---
def eslatmalar(talaba_id):
    return _rows("SELECT * FROM eslatmalar WHERE talaba_id = ? ORDER BY bajarildi, muddat", (talaba_id,))


def eslatma_qoshish(talaba_id, matn, muddat):
    with get_connection() as c:
        c.execute("INSERT INTO eslatmalar (talaba_id, matn, muddat) VALUES (?, ?, ?)", (talaba_id, matn, muddat))


def eslatma_belgi(eslatma_id, talaba_id, bajarildi):
    with get_connection() as c:
        return c.execute(
            "UPDATE eslatmalar SET bajarildi = ? WHERE id = ? AND talaba_id = ?",
            (1 if bajarildi else 0, eslatma_id, talaba_id),
        ).rowcount


def eslatma_ochirish(eslatma_id, talaba_id):
    with get_connection() as c:
        return c.execute("DELETE FROM eslatmalar WHERE id = ? AND talaba_id = ?", (eslatma_id, talaba_id)).rowcount

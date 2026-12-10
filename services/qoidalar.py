"""
BIZNES-MANTIQ: universitet qoidalari bitta joyda.
Qoida o'zgarsa (masalan, "A'lo" 90 dan boshlansa), faqat shu fayl o'zgaradi.
"""
from datetime import date

KUNLAR = {1: "Dushanba", 2: "Seshanba", 3: "Chorshanba", 4: "Payshanba", 5: "Juma", 6: "Shanba"}

# Baho turlari va maksimal ballari (jami 100)
BAHO_TURLARI = {"joriy": 30, "oraliq": 20, "yakuniy": 50}
TUR_NOMLARI = {"joriy": "Joriy", "oraliq": "Oraliq", "yakuniy": "Yakuniy"}

DAVOMAT_HOLATLARI = {"keldi": "Keldi", "kelmadi": "Kelmadi", "sababli": "Sababli"}
DAVOMAT_CHEGARA = 75  # foizdan past bo'lsa ogohlantirish


class Xato(Exception):
    """Qoida buzilganda foydalanuvchiga ko'rsatiladigan xato."""


def ballni_bahoga(ball):
    """100 ballik natijani 5 ballik bahoga aylantiradi: (raqam, nomi)."""
    if ball is None:
        return None, "—"
    if ball >= 86:
        return 5, "A'lo"
    if ball >= 71:
        return 4, "Yaxshi"
    if ball >= 55:
        return 3, "Qoniqarli"
    return 2, "Qoniqarsiz"


def fan_natijasi(baholar):
    """baholar: {'joriy': 27, 'oraliq': 18, ...} → jami, baho, yakunlanganmi."""
    jami = sum(baholar.values()) if baholar else None
    yakunlangan = "yakuniy" in baholar
    raqam, nomi = ballni_bahoga(jami) if yakunlangan else (None, "Jarayonda")
    return {"jami": jami, "baho": raqam, "baho_nomi": nomi, "yakunlangan": yakunlangan}


def gpa(fanlar):
    """Kredit bo'yicha o'rtacha (5 ballik). Faqat yakunlangan fanlar hisobga olinadi."""
    yakunlangan = [f for f in fanlar if f["yakunlangan"]]
    kreditlar = sum(f["kredit"] for f in yakunlangan)
    if not kreditlar:
        return None
    return round(sum(f["baho"] * f["kredit"] for f in yakunlangan) / kreditlar, 2)


def davomat_foizi(keldi, jami):
    return round(100 * keldi / jami) if jami else None


def bugungi_kun():
    return date.today().isoweekday()  # 1 = Dushanba ... 7 = Yakshanba


def sana_oqi(matn):
    try:
        return date.fromisoformat(matn)
    except (TypeError, ValueError):
        raise Xato("Sana noto'g'ri formatda.")


def muddat_holati(muddat_matn, bajarildi):
    """Topshiriq uchun: necha kun qoldi va qanday holatda."""
    qoldi = (date.fromisoformat(muddat_matn) - date.today()).days
    if bajarildi:
        return qoldi, "bajarildi", "Bajarildi"
    if qoldi < 0:
        return qoldi, "kechikdi", f"{-qoldi} kun kechikdi"
    if qoldi == 0:
        return qoldi, "shoshilinch", "Bugun!"
    if qoldi <= 2:
        return qoldi, "shoshilinch", f"{qoldi} kun qoldi"
    return qoldi, "oddiy", f"{qoldi} kun qoldi"

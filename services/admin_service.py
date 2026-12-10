"""BIZNES-MANTIQ: administrator — foydalanuvchilar, guruhlar, fanlar, jadval."""
import re

from werkzeug.security import generate_password_hash

from repositories import foydalanuvchilar, oquv
from services import qoidalar as q
from services.auth_service import parol_qoidasi


def statistika():
    return {**foydalanuvchilar.sanoq(), **oquv.sanoq()}


def foydalanuvchi_qoshish(ism, login, parol, rol, guruh_id):
    ism = (ism or "").strip()
    login = (login or "").strip().lower()
    if len(ism) < 3:
        raise q.Xato("Ism kamida 3 ta harf bo'lsin.")
    if not re.fullmatch(r"[a-z0-9_.]{3,30}", login):
        raise q.Xato("Login 3–30 ta lotin harfi, raqam, nuqta yoki _ dan iborat bo'lsin.")
    if foydalanuvchilar.login_boyicha(login):
        raise q.Xato("Bunday login band.")
    if rol not in ("admin", "oqituvchi", "talaba"):
        raise q.Xato("Rol noto'g'ri.")
    parol_qoidasi(parol)
    if rol == "talaba":
        if not guruh_id:
            raise q.Xato("Talaba uchun guruhni tanlang.")
        guruh_id = int(guruh_id)
    else:
        guruh_id = None
    foydalanuvchilar.qoshish(login, generate_password_hash(parol), ism, rol, guruh_id)


def foydalanuvchi_ochirish(admin, user_id):
    if user_id == admin["id"]:
        raise q.Xato("O'zingizni o'chira olmaysiz.")
    foydalanuvchilar.ochirish(user_id)


def parolni_tiklash(user_id, yangi):
    parol_qoidasi(yangi)
    foydalanuvchilar.parol_yangilash(user_id, generate_password_hash(yangi))


def guruh_qoshish(nomi):
    nomi = (nomi or "").strip().upper()
    if not nomi:
        raise q.Xato("Guruh nomini kiriting.")
    if oquv.guruh_bormi(nomi):
        raise q.Xato("Bunday guruh bor.")
    oquv.guruh_qoshish(nomi)


def fan_qoshish(nomi, kredit, oqituvchi_id):
    nomi = (nomi or "").strip()
    if len(nomi) < 2:
        raise q.Xato("Fan nomini kiriting.")
    if not str(kredit).isdigit() or not 1 <= int(kredit) <= 20:
        raise q.Xato("Kredit 1 dan 20 gacha bo'lsin.")
    oquv.fan_qoshish(nomi, int(kredit), int(oqituvchi_id) if oqituvchi_id else None)


def dars_qoshish(guruh_id, fan_id, kun, vaqt, xona):
    if not (guruh_id and fan_id and kun):
        raise q.Xato("Guruh, fan va kunni tanlang.")
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", vaqt or ""):
        raise q.Xato("Vaqtni SS:DD ko'rinishida kiriting, masalan 08:30.")
    guruh_id, fan_id, kun = int(guruh_id), int(fan_id), int(kun)
    if kun not in q.KUNLAR:
        raise q.Xato("Kun noto'g'ri.")
    if oquv.band_vaqtmi(guruh_id, kun, vaqt):
        raise q.Xato("Bu guruhda shu kuni shu vaqtda boshqa dars bor.")
    oquv.dars_qoshish(guruh_id, fan_id, kun, vaqt, (xona or "").strip())

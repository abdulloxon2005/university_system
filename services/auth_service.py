"""BIZNES-MANTIQ: tizimga kirish va parol qoidalari."""
from werkzeug.security import check_password_hash, generate_password_hash

from repositories import foydalanuvchilar
from services.qoidalar import Xato


def kirish(login, parol):
    user = foydalanuvchilar.login_boyicha((login or "").strip().lower())
    if not user or not check_password_hash(user["parol_hash"], parol or ""):
        raise Xato("Login yoki parol noto'g'ri.")
    return user


def parol_qoidasi(parol):
    if len(parol or "") < 5:
        raise Xato("Parol kamida 5 ta belgidan iborat bo'lishi kerak.")


def parol_almashtirish(user_id, eski, yangi, takror):
    user = foydalanuvchilar.id_boyicha(user_id)
    if not check_password_hash(user["parol_hash"], eski or ""):
        raise Xato("Joriy parol noto'g'ri.")
    if yangi != takror:
        raise Xato("Yangi parollar bir xil emas.")
    parol_qoidasi(yangi)
    foydalanuvchilar.parol_yangilash(user_id, generate_password_hash(yangi))

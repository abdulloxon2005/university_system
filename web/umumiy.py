"""TAQDIMOT QATLAMI: umumiy yordamchilar — kim kirgan, rol tekshiruvi, CSRF himoyasi."""
import secrets
from functools import wraps

from flask import abort, g, redirect, request, session, url_for

from repositories import foydalanuvchilar


def joriy_foydalanuvchi():
    """Har bir so'rovda sessiyadan foydalanuvchini aniqlaydi."""
    user_id = session.get("user_id")
    g.user = foydalanuvchilar.id_boyicha(user_id) if user_id else None
    if user_id and g.user is None:
        session.clear()


def rol_kerak(*rollar):
    """Sahifani faqat ko'rsatilgan rollar ochishi mumkin."""
    def dekorator(f):
        @wraps(f)
        def ichki(*args, **kwargs):
            if g.user is None:
                return redirect(url_for("auth.kirish", keyin=request.path))
            if g.user["rol"] not in rollar:
                abort(403)
            return f(*args, **kwargs)
        return ichki
    return dekorator


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


def csrf_tekshir():
    """Boshqa saytdan soxta forma yuborilishidan himoya."""
    if request.method == "POST" and request.form.get("csrf") != session.get("csrf"):
        abort(400, "Forma eskirgan. Sahifani yangilab, qaytadan urinib ko'ring.")

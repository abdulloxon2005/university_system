"""
ILOVANI ISHGA TUSHIRISH NUQTASI
Qatlamlarni bir-biriga ulaydi. Ishga tushirish:  python app.py
"""
import os
import secrets
from datetime import timedelta
from pathlib import Path

from flask import Flask, g, redirect, url_for
from werkzeug.middleware.proxy_fix import ProxyFix

from data.database import init_db
from services.qoidalar import KUNLAR
from web import admin, auth, oqituvchi, talaba
from web.umumiy import csrf_tekshir, csrf_token, joriy_foydalanuvchi


PRODUCTION = os.environ.get("UNIV_REJIM", "").lower() == "production"


def _maxfiy_kalit():
    """Sessiyalarni imzolash uchun kalit: UNIV_SECRET_KEY, bo'lmasa faylda saqlanadi."""
    if os.environ.get("UNIV_SECRET_KEY"):
        return os.environ["UNIV_SECRET_KEY"]
    if PRODUCTION:
        raise RuntimeError("Productionda UNIV_SECRET_KEY o'rnatilishi shart.")
    fayl = Path(__file__).parent / "data" / "maxfiy.key"
    if not fayl.exists():
        fayl.write_text(secrets.token_hex(32))
    return fayl.read_text().strip()


def create_app():
    app = Flask(__name__)
    app.secret_key = _maxfiy_kalit()
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=PRODUCTION and os.environ.get("UNIV_HTTPS", "1") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=12),
        MAX_CONTENT_LENGTH=1024 * 1024,
    )
    if PRODUCTION:
        # Nginx/Caddy ortida: haqiqiy sxema va host sarlavhalariga ishonish
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

        @app.after_request
        def xavfsizlik_sarlavhalari(javob):
            javob.headers.setdefault("X-Content-Type-Options", "nosniff")
            javob.headers.setdefault("X-Frame-Options", "DENY")
            javob.headers.setdefault("Referrer-Policy", "same-origin")
            if app.config["SESSION_COOKIE_SECURE"]:
                javob.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
            return javob

        @app.get("/health")
        def health():
            return "ok"

    app.before_request(joriy_foydalanuvchi)
    app.before_request(csrf_tekshir)
    app.jinja_env.globals.update(csrf=csrf_token, KUNLAR=KUNLAR, production=PRODUCTION)

    for modul in (auth, talaba, oqituvchi, admin):
        app.register_blueprint(modul.bp)

    @app.get("/")
    def bosh():
        if g.user is None:
            return redirect(url_for("auth.kirish"))
        return redirect(url_for(f"{g.user['rol']}.bosh"))

    init_db()
    return app


if __name__ == "__main__":
    create_app().run(debug=not PRODUCTION)

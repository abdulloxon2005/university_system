"""TAQDIMOT QATLAMI: kirish, chiqish, parolni almashtirish."""
from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from services import auth_service
from services.qoidalar import Xato
from web.umumiy import rol_kerak

bp = Blueprint("auth", __name__)


@bp.route("/kirish", methods=["GET", "POST"])
def kirish():
    if request.method == "POST":
        try:
            user = auth_service.kirish(request.form.get("login"), request.form.get("parol"))
        except Xato as e:
            flash(str(e), "xato")
        else:
            session.clear()
            session["user_id"] = user["id"]
            keyin = request.args.get("keyin", "")
            return redirect(keyin if keyin.startswith("/") and not keyin.startswith("//") else url_for("bosh"))
    return render_template("kirish.html")


@bp.post("/chiqish")
def chiqish():
    session.clear()
    return redirect(url_for("auth.kirish"))


@bp.route("/parol", methods=["GET", "POST"])
@rol_kerak("admin", "oqituvchi", "talaba")
def parol():
    if request.method == "POST":
        try:
            auth_service.parol_almashtirish(
                g.user["id"], request.form.get("eski"), request.form.get("yangi"), request.form.get("takror")
            )
        except Xato as e:
            flash(str(e), "xato")
        else:
            flash("Parol almashtirildi.", "ok")
            return redirect(url_for("bosh"))
    return render_template("parol.html")

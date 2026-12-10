"""TAQDIMOT QATLAMI: talaba sahifalari."""
from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from services import hemis_service, talaba_service
from services.qoidalar import Xato, bugungi_kun
from web.umumiy import rol_kerak

bp = Blueprint("talaba", __name__, url_prefix="/talaba")


@bp.get("/")
@rol_kerak("talaba")
def bosh():
    return render_template("talaba/bosh.html", **talaba_service.bosh_sahifa(g.user))


@bp.get("/jadval")
@rol_kerak("talaba")
def jadval():
    return render_template("talaba/jadval.html", kunlar=talaba_service.jadval(g.user), bugun=bugungi_kun())


@bp.get("/baholar")
@rol_kerak("talaba")
def baholar():
    fanlar, gpa = talaba_service.baholar(g.user)
    return render_template("talaba/baholar.html", fanlar=fanlar, gpa=gpa)


@bp.get("/davomat")
@rol_kerak("talaba")
def davomat():
    fanlar, umumiy, qoldirgan = talaba_service.davomat(g.user)
    return render_template("talaba/davomat.html", fanlar=fanlar, umumiy=umumiy, qoldirgan=qoldirgan)


@bp.get("/topshiriqlar")
@rol_kerak("talaba")
def topshiriqlar():
    return render_template("talaba/topshiriqlar.html", royxat=talaba_service.topshiriqlar(g.user),
                           eslatmalar=talaba_service.eslatmalar(g.user))


@bp.post("/topshiriqlar/<int:tid>")
@rol_kerak("talaba")
def topshiriq_belgilash(tid):
    try:
        talaba_service.topshiriq_belgilash(g.user, tid, request.form.get("bajarildi") == "1")
    except Xato as e:
        flash(str(e), "xato")
    return redirect(request.form.get("qaytish") or url_for("talaba.topshiriqlar"))


@bp.post("/eslatmalar")
@rol_kerak("talaba")
def eslatma_qoshish():
    try:
        talaba_service.eslatma_qoshish(g.user, request.form.get("matn"), request.form.get("muddat"))
        flash("Eslatma qo'shildi.", "ok")
    except Xato as e:
        flash(str(e), "xato")
    return redirect(url_for("talaba.topshiriqlar"))


@bp.post("/eslatmalar/<int:eid>")
@rol_kerak("talaba")
def eslatma_belgilash(eid):
    try:
        talaba_service.eslatma_belgilash(g.user, eid, request.form.get("bajarildi") == "1")
    except Xato as e:
        flash(str(e), "xato")
    return redirect(request.form.get("qaytish") or url_for("talaba.topshiriqlar"))


@bp.post("/eslatmalar/<int:eid>/ochirish")
@rol_kerak("talaba")
def eslatma_ochirish(eid):
    try:
        talaba_service.eslatma_ochirish(g.user, eid)
    except Xato as e:
        flash(str(e), "xato")
    return redirect(url_for("talaba.topshiriqlar"))


# --- HEMIS bilan bog'lanish ---
@bp.route("/hemis", methods=["GET", "POST"])
@rol_kerak("talaba")
def hemis():
    if request.method == "POST":
        try:
            hemis_service.sinxronlash(g.user, request.form.get("portal"), request.form.get("login"), request.form.get("parol"))
            flash("HEMIS ma'lumotlari yangilandi.", "ok")
        except Xato as e:
            flash(str(e), "xato")
        return redirect(url_for("talaba.hemis"))
    return render_template("talaba/hemis.html", m=hemis_service.saqlangan(g.user, request.args.get("semestr")))


@bp.post("/hemis/uzish")
@rol_kerak("talaba")
def hemis_uzish():
    hemis_service.uzish(g.user)
    flash("HEMIS ma'lumotlari o'chirildi.", "ok")
    return redirect(url_for("talaba.hemis"))

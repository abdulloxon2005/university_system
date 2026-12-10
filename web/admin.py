"""TAQDIMOT QATLAMI: administrator sahifalari."""
from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from repositories import foydalanuvchilar, oquv
from services import admin_service as srv
from services.qoidalar import KUNLAR, Xato
from web.umumiy import rol_kerak

bp = Blueprint("admin", __name__, url_prefix="/admin")


def _bajar(funksiya, ok_matn, *args):
    try:
        funksiya(*args)
        flash(ok_matn, "ok")
    except Xato as e:
        flash(str(e), "xato")


@bp.get("/")
@rol_kerak("admin")
def bosh():
    return render_template("admin/bosh.html", s=srv.statistika())


@bp.route("/foydalanuvchilar", methods=["GET", "POST"])
@rol_kerak("admin")
def foydalanuvchilar_sahifa():
    if request.method == "POST":
        f = request.form
        _bajar(srv.foydalanuvchi_qoshish, "Foydalanuvchi qo'shildi.",
               f.get("ism"), f.get("login"), f.get("parol"), f.get("rol"), f.get("guruh"))
        return redirect(url_for("admin.foydalanuvchilar_sahifa"))
    return render_template("admin/foydalanuvchilar.html",
                           royxat=foydalanuvchilar.royxat(), guruhlar=oquv.guruhlar())


@bp.post("/foydalanuvchilar/<int:uid>/ochirish")
@rol_kerak("admin")
def foydalanuvchi_ochirish(uid):
    _bajar(srv.foydalanuvchi_ochirish, "Foydalanuvchi o'chirildi.", g.user, uid)
    return redirect(url_for("admin.foydalanuvchilar_sahifa"))


@bp.post("/foydalanuvchilar/<int:uid>/parol")
@rol_kerak("admin")
def parol_tiklash(uid):
    _bajar(srv.parolni_tiklash, "Parol yangilandi.", uid, request.form.get("parol"))
    return redirect(url_for("admin.foydalanuvchilar_sahifa"))


@bp.route("/oquv", methods=["GET", "POST"])
@rol_kerak("admin")
def oquv_sahifa():
    if request.method == "POST":
        f = request.form
        if f.get("tur") == "guruh":
            _bajar(srv.guruh_qoshish, "Guruh qo'shildi.", f.get("nomi"))
        elif f.get("tur") == "fan":
            _bajar(srv.fan_qoshish, "Fan qo'shildi.", f.get("nomi"), f.get("kredit"), f.get("oqituvchi"))
        return redirect(url_for("admin.oquv_sahifa"))
    return render_template("admin/oquv.html", guruhlar=oquv.guruhlar(), fanlar=oquv.fanlar(),
                           oqituvchilar=foydalanuvchilar.oqituvchilar())


@bp.post("/guruh/<int:gid>/ochirish")
@rol_kerak("admin")
def guruh_ochirish(gid):
    oquv.guruh_ochirish(gid)
    flash("Guruh o'chirildi.", "ok")
    return redirect(url_for("admin.oquv_sahifa"))


@bp.post("/fan/<int:fid>/ochirish")
@rol_kerak("admin")
def fan_ochirish(fid):
    oquv.fan_ochirish(fid)
    flash("Fan o'chirildi.", "ok")
    return redirect(url_for("admin.oquv_sahifa"))


@bp.route("/jadval", methods=["GET", "POST"])
@rol_kerak("admin")
def jadval():
    guruhlar = oquv.guruhlar()
    guruh_id = request.values.get("guruh", type=int) or (guruhlar[0]["id"] if guruhlar else None)
    if request.method == "POST":
        f = request.form
        _bajar(srv.dars_qoshish, "Dars jadvalga qo'shildi.", guruh_id, f.get("fan"), f.get("kun"), f.get("vaqt"), f.get("xona"))
        return redirect(url_for("admin.jadval", guruh=guruh_id))
    darslar = oquv.guruh_darslari(guruh_id) if guruh_id else []
    return render_template("admin/jadval.html", guruhlar=guruhlar, guruh_id=guruh_id, darslar=darslar,
                           fanlar=oquv.fanlar(), kunlar=KUNLAR)


@bp.post("/dars/<int:did>/ochirish")
@rol_kerak("admin")
def dars_ochirish(did):
    guruh = request.form.get("guruh")
    oquv.dars_ochirish(did)
    flash("Dars o'chirildi.", "ok")
    return redirect(url_for("admin.jadval", guruh=guruh))

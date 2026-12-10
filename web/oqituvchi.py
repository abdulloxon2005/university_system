"""TAQDIMOT QATLAMI: o'qituvchi sahifalari."""
import io
from datetime import date

from flask import Blueprint, flash, g, redirect, render_template, request, send_file, url_for

from services import oqituvchi_service as srv
from services.qoidalar import BAHO_TURLARI, DAVOMAT_HOLATLARI, KUNLAR, TUR_NOMLARI, Xato
from web.umumiy import rol_kerak

bp = Blueprint("oqituvchi", __name__, url_prefix="/oqituvchi")


@bp.get("/")
@rol_kerak("oqituvchi")
def bosh():
    return render_template("oqituvchi/bosh.html", **srv.bosh_sahifa(g.user))


@bp.route("/davomat", methods=["GET", "POST"])
@rol_kerak("oqituvchi")
def davomat():
    darslar = srv.darslarim(g.user)
    dars_id = request.values.get("dars", type=int)
    sana = request.values.get("sana")
    if dars_id and not sana:
        dars = next((d for d in darslar if d["id"] == dars_id), None)
        sana = srv.oxirgi_dars_sanasi(dars) if dars else date.today().isoformat()

    if request.method == "POST":
        holatlar = {int(k[2:]): v for k, v in request.form.items() if k.startswith("h_")}
        try:
            n = srv.davomat_saqlash(g.user, dars_id, sana, holatlar)
            flash(f"Davomat saqlandi: {n} ta talaba.", "ok")
        except Xato as e:
            flash(str(e), "xato")
        return redirect(url_for("oqituvchi.davomat", dars=dars_id, sana=sana))

    dars = talabalar = None
    olingan = False
    if dars_id:
        try:
            dars, talabalar, olingan = srv.davomat_varaqasi(g.user, dars_id, sana)
        except Xato as e:
            flash(str(e), "xato")
    return render_template(
        "oqituvchi/davomat.html", darslar=darslar, dars=dars, dars_id=dars_id, sana=sana,
        talabalar=talabalar, olingan=olingan, holatlar=DAVOMAT_HOLATLARI, kunlar=KUNLAR,
    )


@bp.route("/baholar", methods=["GET", "POST"])
@rol_kerak("oqituvchi")
def baholar():
    juftlar = srv.bosh_sahifa(g.user)["juftlar"]
    fan_id = request.values.get("fan", type=int)
    guruh_id = request.values.get("guruh", type=int)
    if request.method == "POST":
        try:
            srv.baholar_saqlash(g.user, fan_id, guruh_id, request.form)
            flash("Baholar saqlandi.", "ok")
            return redirect(url_for("oqituvchi.baholar", fan=fan_id, guruh=guruh_id))
        except Xato as e:
            flash(str(e), "xato")
    juft = talabalar = None
    if fan_id and guruh_id:
        try:
            juft, talabalar = srv.baholar_jadvali(g.user, fan_id, guruh_id)
        except Xato as e:
            flash(str(e), "xato")
    return render_template(
        "oqituvchi/baholar.html", juftlar=juftlar, juft=juft, talabalar=talabalar,
        fan_id=fan_id, guruh_id=guruh_id, turlar=BAHO_TURLARI, tur_nomlari=TUR_NOMLARI,
    )


XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _excel_javob(funksiya, qaytish):
    """Excel faylni yuklab berish; xato bo'lsa, sahifaga qaytarish."""
    try:
        fayl, nom = funksiya(g.user, request.args.get("fan", type=int), request.args.get("guruh", type=int))
    except Xato as e:
        flash(str(e), "xato")
        return redirect(url_for(qaytish))
    return send_file(io.BytesIO(fayl), mimetype=XLSX, as_attachment=True, download_name=nom)


@bp.get("/baholar.xlsx")
@rol_kerak("oqituvchi")
def baholar_excel():
    return _excel_javob(srv.baholar_excel, "oqituvchi.baholar")


@bp.get("/davomat-hisoboti")
@rol_kerak("oqituvchi")
def davomat_hisoboti():
    juftlar = srv.bosh_sahifa(g.user)["juftlar"]
    fan_id = request.args.get("fan", type=int)
    guruh_id = request.args.get("guruh", type=int)
    juft = hisobot = None
    if fan_id and guruh_id:
        try:
            juft, hisobot = srv.davomat_hisoboti(g.user, fan_id, guruh_id)
        except Xato as e:
            flash(str(e), "xato")
    return render_template("oqituvchi/davomat_hisoboti.html", juftlar=juftlar, juft=juft,
                           hisobot=hisobot, fan_id=fan_id, guruh_id=guruh_id)


@bp.get("/davomat-hisoboti.xlsx")
@rol_kerak("oqituvchi")
def davomat_excel():
    return _excel_javob(srv.davomat_excel, "oqituvchi.davomat_hisoboti")


@bp.route("/topshiriqlar", methods=["GET", "POST"])
@rol_kerak("oqituvchi")
def topshiriqlar():
    if request.method == "POST":
        try:
            fan_id, guruh_id = map(int, (request.form.get("juft") or "0:0").split(":"))
            srv.topshiriq_berish(g.user, fan_id, guruh_id, request.form.get("sarlavha"),
                                 request.form.get("tavsif"), request.form.get("muddat"))
            flash("Topshiriq berildi.", "ok")
            return redirect(url_for("oqituvchi.topshiriqlar"))
        except (Xato, ValueError) as e:
            flash(str(e) if isinstance(e, Xato) else "Fan va guruhni tanlang.", "xato")
    return render_template(
        "oqituvchi/topshiriqlar.html", royxat=srv.topshiriqlarim(g.user),
        juftlar=srv.bosh_sahifa(g.user)["juftlar"], bugun=date.today().isoformat(),
    )


@bp.post("/topshiriqlar/<int:tid>/ochirish")
@rol_kerak("oqituvchi")
def topshiriq_ochirish(tid):
    try:
        srv.topshiriq_ochirish(g.user, tid)
        flash("Topshiriq o'chirildi.", "ok")
    except Xato as e:
        flash(str(e), "xato")
    return redirect(url_for("oqituvchi.topshiriqlar"))

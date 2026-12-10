"""
BIZNES-MANTIQ: Excel (.xlsx) hisobotlarini tayyorlash.
Ma'lumotni servislardan oladi va chiroyli jadval ko'rinishida faylga yozadi.
"""
import io
from datetime import date

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

SARLAVHA_FON = PatternFill("solid", fgColor="1E1B34")
SARLAVHA_SHRIFT = Font(bold=True, color="FFFFFF")
QIZIL = PatternFill("solid", fgColor="FBE7DC")
YASHIL = PatternFill("solid", fgColor="E3F3EA")
SARIQ = PatternFill("solid", fgColor="FFF2D6")
CHIZIQ = Border(bottom=Side(style="thin", color="E4E1EC"))


def _varaq_boshi(ws, nom, qatorlar):
    """Varaq tepasiga hisobot nomi va ma'lumot qatorlarini yozadi."""
    ws["A1"] = nom
    ws["A1"].font = Font(bold=True, size=14)
    for i, matn in enumerate(qatorlar, start=2):
        ws.cell(row=i, column=1, value=matn).font = Font(color="55526B")
    return len(qatorlar) + 3  # jadval boshlanadigan qator


def _jadval_sarlavhasi(ws, qator, ustunlar):
    for i, matn in enumerate(ustunlar, start=1):
        c = ws.cell(row=qator, column=i, value=matn)
        c.fill, c.font = SARLAVHA_FON, SARLAVHA_SHRIFT
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[qator].height = 30
    ws.freeze_panes = ws.cell(row=qator + 1, column=2)


def _kengliklar(ws, kengliklar):
    for i, k in enumerate(kengliklar, start=1):
        ws.column_dimensions[get_column_letter(i)].width = k


def _baytlar(wb):
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def baholar_xlsx(juft, oqituvchi_ism, talabalar):
    wb = Workbook()
    ws = wb.active
    ws.title = "Baholar"
    q = _varaq_boshi(ws, f"Baholar qaydnomasi: {juft['fan']}", [
        f"Guruh: {juft['guruh']}", f"O‘qituvchi: {oqituvchi_ism}", f"Sana: {date.today():%d.%m.%Y}",
    ])
    _jadval_sarlavhasi(ws, q, ["№", "Talaba", "Joriy (30)", "Oraliq (20)", "Yakuniy (50)", "Jami (100)", "Baho"])
    for n, t in enumerate(talabalar, start=1):
        b = t["ballar"]
        qator = [n, t["ism"], b.get("joriy"), b.get("oraliq"), b.get("yakuniy"), t["jami"],
                 f"{t['baho_nomi']} ({t['baho']})" if t["baho"] else t["baho_nomi"]]
        for i, v in enumerate(qator, start=1):
            c = ws.cell(row=q + n, column=i, value=v)
            c.border = CHIZIQ
            if i != 2:
                c.alignment = Alignment(horizontal="center")
        if t["baho"]:
            ws.cell(row=q + n, column=7).fill = {5: YASHIL, 4: YASHIL, 3: SARIQ, 2: QIZIL}[t["baho"]]
    _kengliklar(ws, [5, 28, 12, 12, 13, 12, 18])
    return _baytlar(wb)


def davomat_xlsx(juft, oqituvchi_ism, hisobot, jurnal, chegara):
    wb = Workbook()

    # 1-varaq: umumiy statistika
    ws = wb.active
    ws.title = "Statistika"
    q = _varaq_boshi(ws, f"Davomat hisoboti: {juft['fan']}", [
        f"Guruh: {juft['guruh']}", f"O‘qituvchi: {oqituvchi_ism}",
        f"Sana: {date.today():%d.%m.%Y}", f"Qizil — davomat {chegara}% dan past",
    ])
    _jadval_sarlavhasi(ws, q, ["№", "Talaba", "Jami dars", "Keldi", "Sababsiz", "Sababli", "Davomat %"])
    for n, t in enumerate(hisobot["talabalar"], start=1):
        qator = [n, t["ism"], t["jami"], t["keldi"], t["kelmadi"], t["sababli"],
                 t["foiz"] / 100 if t["foiz"] is not None else None]
        for i, v in enumerate(qator, start=1):
            c = ws.cell(row=q + n, column=i, value=v)
            c.border = CHIZIQ
            if i != 2:
                c.alignment = Alignment(horizontal="center")
        foiz = ws.cell(row=q + n, column=7)
        foiz.number_format = "0%"
        if t["xavf"]:
            for i in range(1, 8):
                ws.cell(row=q + n, column=i).fill = QIZIL
    _kengliklar(ws, [5, 28, 11, 9, 11, 10, 12])

    # 2-varaq: sana bo'yicha jurnal
    wj = wb.create_sheet("Jurnal")
    sanalar = sorted({(j["sana"], j["vaqt"]) for j in jurnal})
    belgi = {"keldi": "+", "kelmadi": "–", "sababli": "S"}
    yozuv = {(j["talaba_id"], j["sana"], j["vaqt"]): j["holat"] for j in jurnal}
    _jadval_sarlavhasi(wj, 1, ["Talaba"] + [f"{s[8:10]}.{s[5:7]}\n{v}" for s, v in sanalar])
    for n, t in enumerate(hisobot["talabalar"], start=2):
        wj.cell(row=n, column=1, value=t["ism"]).border = CHIZIQ
        for i, (s, v) in enumerate(sanalar, start=2):
            holat = yozuv.get((t["id"], s, v))
            c = wj.cell(row=n, column=i, value=belgi.get(holat, ""))
            c.alignment = Alignment(horizontal="center")
            c.border = CHIZIQ
            if holat == "kelmadi":
                c.fill = QIZIL
            elif holat == "sababli":
                c.fill = SARIQ
    wj.column_dimensions["A"].width = 28
    for i in range(2, len(sanalar) + 2):
        wj.column_dimensions[get_column_letter(i)].width = 9
    oxiri = len(hisobot["talabalar"]) + 3
    wj.cell(row=oxiri, column=1, value="Belgilar:  + keldi    – sababsiz kelmadi    S sababli").font = Font(color="55526B")
    return _baytlar(wb)

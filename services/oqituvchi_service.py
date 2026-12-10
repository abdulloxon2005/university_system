"""BIZNES-MANTIQ: o'qituvchi uchun davomat, baholar va topshiriqlar."""
from datetime import date

from repositories import foydalanuvchilar, natijalar, oquv
from services import excel_hisobot
from services import qoidalar as q


def _oz_darsi(oqituvchi, dars_id):
    dars = oquv.dars_topish(dars_id)
    if not dars or dars["oqituvchi_id"] != oqituvchi["id"]:
        raise q.Xato("Bu dars sizga tegishli emas.")
    return dars


def _oz_fan_guruhi(oqituvchi, fan_id, guruh_id):
    for p in oquv.oqituvchi_fan_guruhlari(oqituvchi["id"]):
        if p["fan_id"] == fan_id and p["guruh_id"] == guruh_id:
            return p
    raise q.Xato("Bu fan va guruh sizga biriktirilmagan.")


def bosh_sahifa(oqituvchi):
    darslar = oquv.oqituvchi_darslari(oqituvchi["id"])
    bugun = [d for d in darslar if d["kun"] == q.bugungi_kun()]
    return {
        "bugun": bugun,
        "kun_nomi": q.KUNLAR.get(q.bugungi_kun(), "Yakshanba"),
        "juftlar": oquv.oqituvchi_fan_guruhlari(oqituvchi["id"]),
        "topshiriqlar": natijalar.oqituvchi_topshiriqlari(oqituvchi["id"])[:5],
        "haftalik": len(darslar),
    }


def darslarim(oqituvchi):
    return oquv.oqituvchi_darslari(oqituvchi["id"])


# --- Davomat ---
def davomat_varaqasi(oqituvchi, dars_id, sana_matn):
    dars = _oz_darsi(oqituvchi, dars_id)
    sana = q.sana_oqi(sana_matn)
    if sana.isoweekday() != dars["kun"]:
        raise q.Xato(f"Bu dars {q.KUNLAR[dars['kun']]} kunlari o'tiladi, tanlangan sana esa boshqa kun.")
    if sana > date.today():
        raise q.Xato("Kelajakdagi sana uchun davomat olib bo'lmaydi.")
    talabalar = foydalanuvchilar.guruh_talabalari(dars["guruh_id"])
    mavjud = natijalar.dars_davomati(dars_id, sana.isoformat())
    for t in talabalar:
        t["holat"] = mavjud.get(t["id"], "keldi")
    return dars, talabalar, bool(mavjud)


def davomat_saqlash(oqituvchi, dars_id, sana_matn, holatlar):
    dars, talabalar, _ = davomat_varaqasi(oqituvchi, dars_id, sana_matn)
    for t in talabalar:
        holat = holatlar.get(t["id"], "keldi")
        if holat not in q.DAVOMAT_HOLATLARI:
            raise q.Xato("Davomat holati noto'g'ri.")
        natijalar.davomat_saqlash(dars_id, t["id"], sana_matn, holat)
    return len(talabalar)


def oxirgi_dars_sanasi(dars):
    """Dars kuniga to'g'ri keladigan eng yaqin o'tgan (yoki bugungi) sana."""
    bugun = date.today()
    farq = (bugun.isoweekday() - dars["kun"]) % 7
    return date.fromordinal(bugun.toordinal() - farq).isoformat()


# --- Baholar ---
def baholar_jadvali(oqituvchi, fan_id, guruh_id):
    juft = _oz_fan_guruhi(oqituvchi, fan_id, guruh_id)
    talabalar = foydalanuvchilar.guruh_talabalari(guruh_id)
    ballar = {}
    for b in natijalar.fan_baholari(fan_id, [t["id"] for t in talabalar]):
        ballar.setdefault(b["talaba_id"], {})[b["turi"]] = b["ball"]
    for t in talabalar:
        t["ballar"] = ballar.get(t["id"], {})
        t.update(q.fan_natijasi(t["ballar"]))
    return juft, talabalar


def baholar_saqlash(oqituvchi, fan_id, guruh_id, forma):
    _oz_fan_guruhi(oqituvchi, fan_id, guruh_id)
    talabalar = foydalanuvchilar.guruh_talabalari(guruh_id)
    # Avval hammasini tekshiramiz, keyin saqlaymiz: yarim-yorti saqlanib qolmasin
    yozuvlar = []
    for t in talabalar:
        for turi, maks in q.BAHO_TURLARI.items():
            qiymat = (forma.get(f"{t['id']}_{turi}") or "").strip()
            if qiymat == "":
                yozuvlar.append((t["id"], turi, None))
                continue
            if not qiymat.isdigit() or not 0 <= int(qiymat) <= maks:
                raise q.Xato(f"{t['ism']}: {q.TUR_NOMLARI[turi].lower()} ball 0 dan {maks} gacha bo'lishi kerak.")
            yozuvlar.append((t["id"], turi, int(qiymat)))
    for talaba_id, turi, ball in yozuvlar:
        if ball is None:
            natijalar.baho_ochirish(talaba_id, fan_id, turi)
        else:
            natijalar.baho_saqlash(talaba_id, fan_id, turi, ball)


def baholar_excel(oqituvchi, fan_id, guruh_id):
    juft, talabalar = baholar_jadvali(oqituvchi, fan_id, guruh_id)
    fayl = excel_hisobot.baholar_xlsx(juft, oqituvchi["ism"], talabalar)
    return fayl, _fayl_nomi(juft, "baholar")


# --- Davomat hisoboti ---
def davomat_hisoboti(oqituvchi, fan_id, guruh_id):
    juft = _oz_fan_guruhi(oqituvchi, fan_id, guruh_id)
    talabalar = natijalar.guruh_davomat_statistikasi(fan_id, guruh_id)
    jami = keldi = 0
    for t in talabalar:
        t["foiz"] = q.davomat_foizi(t["keldi"], t["jami"])
        t["xavf"] = t["foiz"] is not None and t["foiz"] < q.DAVOMAT_CHEGARA
        jami += t["jami"]
        keldi += t["keldi"]
    # Eng ko'p qoldirganlar yuqorida
    talabalar.sort(key=lambda t: (t["foiz"] is None, t["foiz"] if t["foiz"] is not None else 0, t["ism"]))
    return juft, {
        "talabalar": talabalar,
        "ortacha": q.davomat_foizi(keldi, jami),
        "xavfdagilar": sum(t["xavf"] for t in talabalar),
        "darslar_soni": len({(j["sana"], j["vaqt"]) for j in natijalar.guruh_davomat_jurnali(fan_id, guruh_id)}),
        "chegara": q.DAVOMAT_CHEGARA,
    }


def davomat_excel(oqituvchi, fan_id, guruh_id):
    juft, hisobot = davomat_hisoboti(oqituvchi, fan_id, guruh_id)
    jurnal = natijalar.guruh_davomat_jurnali(fan_id, guruh_id)
    fayl = excel_hisobot.davomat_xlsx(juft, oqituvchi["ism"], hisobot, jurnal, q.DAVOMAT_CHEGARA)
    return fayl, _fayl_nomi(juft, "davomat")


def _fayl_nomi(juft, tur):
    nom = f"{juft['fan']}_{juft['guruh']}_{tur}_{date.today():%Y-%m-%d}.xlsx"
    return nom.replace(" ", "_").replace("'", "").replace("‘", "")


# --- Topshiriqlar ---
def topshiriqlarim(oqituvchi):
    royxat = natijalar.oqituvchi_topshiriqlari(oqituvchi["id"])
    for t in royxat:
        t["qoldi"], t["holat"], t["holat_matn"] = q.muddat_holati(t["muddat"], False)
    return royxat


def topshiriq_berish(oqituvchi, fan_id, guruh_id, sarlavha, tavsif, muddat):
    _oz_fan_guruhi(oqituvchi, fan_id, guruh_id)
    sarlavha = (sarlavha or "").strip()
    if len(sarlavha) < 3:
        raise q.Xato("Topshiriq nomi kamida 3 ta belgi bo'lsin.")
    if q.sana_oqi(muddat) < date.today():
        raise q.Xato("Muddat o'tib ketgan sana bo'lishi mumkin emas.")
    natijalar.topshiriq_qoshish(fan_id, guruh_id, sarlavha, (tavsif or "").strip(), muddat)


def topshiriq_ochirish(oqituvchi, topshiriq_id):
    t = natijalar.topshiriq_topish(topshiriq_id)
    if not t or t["oqituvchi_id"] != oqituvchi["id"]:
        raise q.Xato("Topshiriq topilmadi.")
    natijalar.topshiriq_ochirish(topshiriq_id)

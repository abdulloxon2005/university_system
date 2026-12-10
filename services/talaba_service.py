"""BIZNES-MANTIQ: talaba ko'radigan ma'lumotlar."""
from repositories import natijalar, oquv
from services import qoidalar as q


def jadval(talaba):
    darslar = oquv.guruh_darslari(talaba["guruh_id"]) if talaba["guruh_id"] else []
    kunlar = {k: [] for k in q.KUNLAR}
    for d in darslar:
        kunlar[d["kun"]].append(d)
    return kunlar


def bugungi_darslar(talaba):
    return jadval(talaba).get(q.bugungi_kun(), [])


def baholar(talaba):
    fanlar = oquv.guruh_fanlari(talaba["guruh_id"]) if talaba["guruh_id"] else []
    ballar = {}
    for b in natijalar.talaba_baholari(talaba["id"]):
        ballar.setdefault(b["fan_id"], {})[b["turi"]] = b["ball"]
    natija = []
    for f in fanlar:
        fb = ballar.get(f["id"], {})
        natija.append({**f, "ballar": fb, **q.fan_natijasi(fb)})
    return natija, q.gpa(natija)


def davomat(talaba):
    fanlar = []
    jami = keldi = 0
    for f in natijalar.talaba_davomati(talaba["id"]):
        f["foiz"] = q.davomat_foizi(f["keldi"], f["jami"])
        f["xavf"] = f["foiz"] is not None and f["foiz"] < q.DAVOMAT_CHEGARA
        fanlar.append(f)
        jami += f["jami"]
        keldi += f["keldi"]
    return fanlar, q.davomat_foizi(keldi, jami), natijalar.talaba_qoldirgan_kunlar(talaba["id"])


def topshiriqlar(talaba):
    royxat = natijalar.guruh_topshiriqlari(talaba["guruh_id"], talaba["id"]) if talaba["guruh_id"] else []
    for t in royxat:
        t["qoldi"], t["holat"], t["holat_matn"] = q.muddat_holati(t["muddat"], t["bajarildi"])
    # Avval bajarilmaganlar (muddati yaqinroq), keyin bajarilganlar
    royxat.sort(key=lambda t: (t["bajarildi"], t["muddat"]))
    return royxat


def topshiriq_belgilash(talaba, topshiriq_id, bajarildi):
    t = natijalar.topshiriq_topish(topshiriq_id)
    if not t or t["guruh_id"] != talaba["guruh_id"]:
        raise q.Xato("Topshiriq topilmadi.")
    natijalar.bajarildi_belgisi(topshiriq_id, talaba["id"], bajarildi)


def eslatmalar(talaba):
    royxat = natijalar.eslatmalar(talaba["id"])
    for e in royxat:
        e["qoldi"], e["holat"], e["holat_matn"] = q.muddat_holati(e["muddat"], e["bajarildi"])
    return royxat


def eslatma_qoshish(talaba, matn, muddat):
    matn = (matn or "").strip()
    if len(matn) < 2:
        raise q.Xato("Eslatma matnini yozing.")
    if len(matn) > 200:
        raise q.Xato("Eslatma 200 belgidan oshmasin.")
    q.sana_oqi(muddat)
    natijalar.eslatma_qoshish(talaba["id"], matn, muddat)


def eslatma_belgilash(talaba, eslatma_id, bajarildi):
    if not natijalar.eslatma_belgi(eslatma_id, talaba["id"], bajarildi):
        raise q.Xato("Eslatma topilmadi.")


def eslatma_ochirish(talaba, eslatma_id):
    if not natijalar.eslatma_ochirish(eslatma_id, talaba["id"]):
        raise q.Xato("Eslatma topilmadi.")


def bosh_sahifa(talaba):
    fanlar, gpa = baholar(talaba)
    _, davomat_foiz, _ = davomat(talaba)
    ochiq = [t for t in topshiriqlar(talaba) if not t["bajarildi"]]
    # Yaqin muddatlar: o'qituvchi topshiriqlari va shaxsiy eslatmalar birga
    muddatlar = [{"nom": t["sarlavha"], "izoh": t["fan"], **t} for t in ochiq]
    muddatlar += [{"nom": e["matn"], "izoh": "Shaxsiy eslatma", **e} for e in eslatmalar(talaba) if not e["bajarildi"]]
    muddatlar.sort(key=lambda m: m["muddat"])
    return {
        "bugun": bugungi_darslar(talaba),
        "kun_nomi": q.KUNLAR.get(q.bugungi_kun(), "Yakshanba"),
        "gpa": gpa,
        "davomat": davomat_foiz,
        "muddatlar": muddatlar[:5],
        "ochiq_soni": len(ochiq),
        "fanlar_soni": len(fanlar),
    }

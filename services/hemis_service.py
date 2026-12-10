"""
BIZNES-MANTIQ: HEMIS ma'lumotlarini olish va tushunarli ko'rinishga keltirish.
HEMIS versiyalari farq qilishi mumkin, shuning uchun maydonlar bir nechta nom bilan qidiriladi.
"""
import re
from collections import defaultdict
from datetime import date, datetime

from integratsiya import hemis_client
from integratsiya.hemis_client import HemisXato
from repositories import hemis_kesh
from services import qoidalar as q


def _ol(obj, *yollar, standart=None):
    """Ichma-ich maydonni bir nechta variantdan birinchi topilganini oladi.
    Masalan: _ol(x, "subject.name", "name") """
    for yol in yollar:
        qiymat = obj
        for kalit in yol.split("."):
            qiymat = qiymat.get(kalit) if isinstance(qiymat, dict) else None
            if qiymat is None:
                break
        if qiymat not in (None, ""):
            return qiymat
    return standart


def _sana(qiymat):
    """Unix vaqt (soniya) yoki '2026-12-09' matnini date ga aylantiradi."""
    if qiymat in (None, ""):
        return None
    try:
        if isinstance(qiymat, (int, float)) or str(qiymat).isdigit():
            return datetime.fromtimestamp(int(qiymat)).date()
        return date.fromisoformat(str(qiymat)[:10])
    except (ValueError, OSError):
        return None


def _semestr(e):
    """Elementdan semestr raqamini topadi: '3-semestr' yoki kod 13 -> 3."""
    qiymat = _ol(e, "semester.name", "_semester.name", "curriculumSubject.semester.name", "semester_name",
                 "semesterName", "semester.code", "_semester.code", "curriculumSubject.semester.code",
                 "semester_code", "semester", "_semester")
    if isinstance(qiymat, dict):
        qiymat = qiymat.get("name") or qiymat.get("code")
    if qiymat is None:
        return None
    topilgan = re.search(r"\d+", str(qiymat))
    if not topilgan:
        return None
    n = int(topilgan.group())
    if 11 <= n <= 22:  # HEMIS semestr kodlari: 11 = 1-semestr, 12 = 2-semestr ...
        n -= 10
    return n if 1 <= n <= 12 else None


def _son(qiymat):
    try:
        return float(qiymat)
    except (TypeError, ValueError):
        return 0.0


def _jadval(elementlar):
    darslar = []
    for e in elementlar:
        sana = _sana(_ol(e, "lesson_date", "lessonDate", "date"))
        kun = sana.isoweekday() if sana else _ol(e, "day", "week_day", "weekDay")
        darslar.append({
            "fan": _ol(e, "subject.name", "subject_name", "subject", standart="—"),
            "sana": sana.isoformat() if sana else None,
            "kun": int(kun) if str(kun or "").isdigit() else None,
            "vaqt": _ol(e, "lessonPair.start_time", "lesson_pair.start_time", "start", "start_time", standart=""),
            "tugash": _ol(e, "lessonPair.end_time", "lesson_pair.end_time", "end", "end_time", standart=""),
            "xona": _ol(e, "auditorium.name", "room", "auditorium", standart=""),
            "turi": _ol(e, "trainingType.name", "training_type.name", "type", standart=""),
            "oqituvchi": _ol(e, "employee.name", "teacher.name", "teacher", standart=""),
        })
    bugun = date.today()
    # Agar sanalar bo'lsa: bugundan boshlab keyingi 7 kun
    sanali = [d for d in darslar if d["sana"]]
    if sanali:
        yaqin = [d for d in sanali if 0 <= (date.fromisoformat(d["sana"]) - bugun).days < 7]
        darslar = yaqin or sorted(sanali, key=lambda d: d["sana"])[-30:]
    darslar.sort(key=lambda d: (d["sana"] or "", d["kun"] or 0, str(d["vaqt"])))
    # Kunlar bo'yicha guruhlash
    kunlar = defaultdict(list)
    for d in darslar:
        nom = q.KUNLAR.get(d["kun"], "Yakshanba" if d["kun"] == 7 else "—")
        kunlar[f"{nom}{', ' + d['sana'] if d['sana'] else ''}"].append(d)
    return dict(kunlar)


def _fanlar(elementlar):
    fanlar, korilgan = [], set()
    for e in elementlar:
        fan = {
            "nomi": _ol(e, "curriculumSubject.subject.name", "subject.name", "name", standart="—"),
            "kredit": _ol(e, "curriculumSubject.credit", "credit"),
            "soat": _ol(e, "curriculumSubject.total_acload", "total_acload", "total_hours"),
            "ball": _ol(e, "overallScore.grade", "overall_score.grade", "grade", "ball"),
            "maks": _ol(e, "overallScore.max_ball", "overall_score.max_ball", "max_ball"),
            "semestr": _semestr(e),
        }
        kalit = (str(fan["nomi"]), fan["semestr"])
        if kalit in korilgan:  # bir xil fan bir semestrda ikki marta kelsa
            continue
        korilgan.add(kalit)
        fanlar.append(fan)
    return sorted(fanlar, key=lambda f: (f["semestr"] or 0, str(f["nomi"])))


def _davomat(elementlar):
    """Fanlar bo'yicha qoldirilgan soatlar. HEMIS'da absent_on — sababli, absent_off — sababsiz."""
    fanlar = defaultdict(lambda: {"sababli": 0.0, "sababsiz": 0.0, "kunlar": 0})
    for e in elementlar:
        fan = (_ol(e, "subject.name", "subject_name", standart="—"), _semestr(e))
        if "explicable" in e:
            soat = _son(_ol(e, "absent_on")) + _son(_ol(e, "absent_off"))
            fanlar[fan]["sababli" if e.get("explicable") else "sababsiz"] += soat
        else:
            fanlar[fan]["sababli"] += _son(_ol(e, "absent_on", "excused_hours"))
            fanlar[fan]["sababsiz"] += _son(_ol(e, "absent_off", "unexcused_hours"))
        fanlar[fan]["kunlar"] += 1
    natija = [{"fan": k[0], "semestr": k[1], **v, "jami": v["sababli"] + v["sababsiz"]} for k, v in fanlar.items()]
    return sorted(natija, key=lambda f: -f["jami"])


def sinxronlash(talaba, portal_matn, login, parol):
    """HEMIS'ga kiradi, ma'lumotlarni oladi va nusxasini saqlaydi. Parol saqlanmaydi."""
    if not (login or "").strip() or not parol:
        raise q.Xato("HEMIS login va parolini kiriting.")
    try:
        portal = hemis_client.portal_manzili(portal_matn)
        token = hemis_client.kirish(portal, login.strip(), parol)
        xom = {yol: hemis_client.royxat(portal, token, f"education/{yol}") for yol in ("subjects", "schedule", "attendance")}
    except HemisXato as e:
        raise q.Xato(str(e))
    malumot = {
        "fanlar": _fanlar(xom["subjects"]),
        "jadval": _jadval(xom["schedule"]),
        "davomat": _davomat(xom["attendance"]),
        # Tashxis uchun: har bir ro'yxatning nechta elementi va birinchi elementning maydonlari
        "tashxis": {k: {"soni": len(v), "maydonlar": sorted(v[0].keys()) if v and isinstance(v[0], dict) else [],
                        "semestr": str({m: v[0][m] for m in v[0] if "semest" in m.lower() or "level" in m.lower()})[:200]
                        if v and isinstance(v[0], dict) else ""}
                    for k, v in xom.items()},
    }
    hemis_kesh.saqlash(talaba["id"], portal, malumot, datetime.now().strftime("%Y-%m-%d %H:%M"))
    return malumot


def saqlangan(talaba, semestr_matn=None):
    """Saqlangan ma'lumot; semestr tanlansa, fanlar va davomat shu semestr bo'yicha filtrlanadi."""
    m = hemis_kesh.olish(talaba["id"])
    if not m:
        return None
    semestrlar = sorted({f.get("semestr") for f in m["fanlar"] + m["davomat"] if f.get("semestr")})
    if semestr_matn == "hammasi" or not semestrlar:
        tanlangan = None
    elif str(semestr_matn or "").isdigit() and int(semestr_matn) in semestrlar:
        tanlangan = int(semestr_matn)
    else:
        # Standart: davomati bor eng so'nggi semestr (odatda joriy semestr), bo'lmasa eng kattasi
        davomatli = [d["semestr"] for d in m["davomat"] if d.get("semestr")]
        tanlangan = max(davomatli) if davomatli else semestrlar[-1]
    if tanlangan:
        # Semestri ko'rsatilmagan ro'yxatni filtrlamaymiz (HEMIS uni bermagan bo'lishi mumkin)
        for kalit in ("fanlar", "davomat"):
            if any(x.get("semestr") for x in m[kalit]):
                m[kalit] = [x for x in m[kalit] if x.get("semestr") == tanlangan]
    m["semestrlar"] = [{"raqam": n, "nomi": f"{n}-semestr ({(n + 1) // 2}-kurs)"} for n in semestrlar]
    m["tanlangan"] = tanlangan
    return m


def uzish(talaba):
    hemis_kesh.ochirish(talaba["id"])

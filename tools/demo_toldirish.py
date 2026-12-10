"""
Bazani boshlang'ich ma'lumot bilan to'ldiradi: 2 guruh, 30 talaba, 3 o'qituvchi,
fanlar, dars jadvali va oxirgi 4 haftalik davomat.
Parollar tasodifiy yaratiladi va FAQAT shu skript chiqishida ko'rsatiladi (bazada hash bo'lib saqlanadi).

Ishga tushirish (serverda):
  sudo -u www-data UNIV_DB_PATH=/var/lib/universitet/universitet.db venv/bin/python tools/demo_toldirish.py

Ikkinchi marta ishga tushirsa, hech narsa qo'shmaydi (takror yaratmaydi).
"""
import random
import secrets
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from werkzeug.security import generate_password_hash  # noqa: E402

from data.database import get_connection  # noqa: E402

HARFLAR = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # 0/O, 1/l/I aralashmasin


def yangi_parol():
    return "".join(secrets.choice(HARFLAR) for _ in range(10))


GURUHLAR = ["Kompyuter ilmlari", "Axborot tizimlari"]

OQITUVCHILAR = [  # (login, ism)
    ("b.rahimov", "Bahodir Rahimov"),
    ("n.yusupova", "Nodira Yusupova"),
    ("s.mirzayev", "Sherzod Mirzayev"),
]

# (fan nomi, kredit, o'qituvchi indeksi)
FANLAR = [
    ("Algoritmlar", 6, 0),
    ("Dasturlash asoslari", 5, 0),
    ("Ma'lumotlar bazasi", 6, 1),
    ("Web dasturlash", 4, 1),
    ("Diskret matematika", 5, 2),
    ("Axborot tizimlari tahlili", 5, 2),
]

# (guruh indeksi, fan indeksi, kun 1-6, vaqt, xona). O'qituvchi/xona to'qnashuvlari yo'q.
JADVAL = [
    (0, 0, 1, "08:30", "210"), (0, 4, 1, "10:00", "212"), (0, 2, 2, "08:30", "304"),
    (0, 1, 3, "10:00", "115"), (0, 0, 4, "08:30", "210"), (0, 2, 5, "10:00", "304"),
    (0, 4, 6, "10:00", "212"),
    (1, 3, 1, "13:00", "306"), (1, 5, 2, "10:00", "218"), (1, 1, 3, "08:30", "115"),
    (1, 2, 4, "10:00", "304"), (1, 5, 4, "13:00", "218"), (1, 3, 5, "13:00", "306"),
    (1, 1, 6, "08:30", "115"),
]

ERKAKLAR = ["Aziz", "Bobur", "Jasur", "Sardor", "Javohir", "Otabek", "Dilshod", "Ulugbek",
            "Sherzod", "Behzod", "Doston", "Farrux", "Akmal", "Rustam", "Shahzod"]
AYOLLAR = ["Dilnoza", "Madina", "Malika", "Nilufar", "Zilola", "Gulnora", "Shahnoza", "Sevara",
           "Kamola", "Lola", "Nargiza", "Feruza", "Mohira", "Dildora", "Munisa"]
FAMILIYALAR = ["Karimov", "Rahmonov", "Toshmatov", "Aliyev", "Yusupov", "Abdullayev", "Qodirov",
               "Ergashev", "Nazarov", "Saidov", "Hamidov", "Ismoilov", "Mirzayev", "Sobirov",
               "Tursunov", "Umarov", "Xolmatov", "Normatov", "Olimov", "Rasulov", "Salimov",
               "Tojiyev", "Valiyev", "Zokirov", "Botirov", "Davronov", "Fayziyev", "Ganiyev",
               "Hakimov", "Jalilov"]


def talabalar_royxati():
    """30 ta noyob ism: birinchi 15 tasi 1-guruhga, qolgani 2-guruhga (har birida erkak/ayol aralash)."""
    rnd = random.Random(7)
    ismlar = [(i, "m") for i in ERKAKLAR] + [(i, "f") for i in AYOLLAR]
    rnd.shuffle(ismlar)
    familiyalar = FAMILIYALAR[:]
    rnd.shuffle(familiyalar)
    natija = []
    for (ism, jins), fam in zip(ismlar, familiyalar):
        if jins == "f":
            fam = fam + "a"  # Karimov -> Karimova, Aliyev -> Aliyeva
        natija.append((f"{ism.lower()}.{fam.lower()}", f"{ism} {fam}"))
    return natija


def main():
    conn = get_connection()
    with conn:
        mavjud = conn.execute(
            "SELECT COUNT(*) FROM guruhlar WHERE nomi IN (?, ?)", GURUHLAR
        ).fetchone()[0]
        if mavjud:
            print("Bu guruhlar bazada allaqachon bor. Hech narsa qo'shilmadi.")
            return 1

        hisoblar = []  # (rol, ism, login, parol, guruh)

        def foydalanuvchi(login, ism, rol, guruh_id):
            parol = yangi_parol()
            cur = conn.execute(
                "INSERT INTO users (login, parol_hash, ism, rol, guruh_id) VALUES (?, ?, ?, ?, ?)",
                (login, generate_password_hash(parol), ism, rol, guruh_id),
            )
            return cur.lastrowid, parol

        guruh_idlar = [
            conn.execute("INSERT INTO guruhlar (nomi) VALUES (?)", (n,)).lastrowid for n in GURUHLAR
        ]

        oqituvchi_idlar = []
        for login, ism in OQITUVCHILAR:
            uid, parol = foydalanuvchi(login, ism, "oqituvchi", None)
            oqituvchi_idlar.append(uid)
            hisoblar.append(("O'qituvchi", ism, login, parol, "-"))

        fan_idlar = [
            conn.execute(
                "INSERT INTO fanlar (nomi, kredit, oqituvchi_id) VALUES (?, ?, ?)",
                (nomi, kredit, oqituvchi_idlar[o]),
            ).lastrowid
            for nomi, kredit, o in FANLAR
        ]

        dars_idlar = []  # (dars_id, guruh_idx, kun)
        for g, f, kun, vaqt, xona in JADVAL:
            did = conn.execute(
                "INSERT INTO darslar (guruh_id, fan_id, kun, vaqt, xona) VALUES (?, ?, ?, ?, ?)",
                (guruh_idlar[g], fan_idlar[f], kun, vaqt, xona),
            ).lastrowid
            dars_idlar.append((did, g, kun))

        talabalar = talabalar_royxati()
        guruh_talabalari = {0: [], 1: []}
        for n, (login, ism) in enumerate(talabalar):
            g = 0 if n < 15 else 1
            uid, parol = foydalanuvchi(login, ism, "talaba", guruh_idlar[g])
            guruh_talabalari[g].append(uid)
            hisoblar.append(("Talaba", ism, login, parol, GURUHLAR[g]))

        # Oxirgi 4 hafta davomati (faqat o'tgan sanalar)
        rnd = random.Random(11)
        bugun = date.today()
        for did, g, kun in dars_idlar:
            farq = (bugun.isoweekday() - kun) % 7 or 7
            for hafta in range(4):
                sana = (bugun - timedelta(days=farq + 7 * hafta)).isoformat()
                for tid in guruh_talabalari[g]:
                    x = rnd.random()
                    holat = "keldi" if x < 0.86 else ("sababli" if x < 0.93 else "kelmadi")
                    conn.execute(
                        "INSERT INTO davomat (dars_id, talaba_id, sana, holat) VALUES (?, ?, ?, ?)",
                        (did, tid, sana, holat),
                    )

    print(f"Qo'shildi: {len(GURUHLAR)} guruh, {len(OQITUVCHILAR)} o'qituvchi, {len(talabalar)} talaba, "
          f"{len(FANLAR)} fan, {len(JADVAL)} dars, 4 haftalik davomat.\n")
    print("Parollarni hozir nusxalab oling: ular boshqa ko'rsatilmaydi (bazada faqat hash).\n")
    print(f"{'Rol':<11}{'Ism':<22}{'Login':<24}{'Parol':<13}Guruh")
    print("-" * 84)
    for rol, ism, login, parol, guruh in hisoblar:
        print(f"{rol:<11}{ism:<22}{login:<24}{parol:<13}{guruh}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

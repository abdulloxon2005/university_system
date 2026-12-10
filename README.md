# Universitet axborot tizimi

Talaba, o'qituvchi va administrator uchun veb-ilova: dars jadvali, davomat, baholar va GPA, topshiriqlar.
Qatlamli arxitektura asosida qurilgan (Python + Flask + SQLite).

## Ishga tushirish (Windows, VS Code terminali)

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt     # Flask va openpyxl
python app.py
```
Brauzerda: http://127.0.0.1:5000

## Sinov loginlari

| Rol | Login | Parol |
|---|---|---|
| Administrator | admin | admin123 |
| O'qituvchi | aliyev | 12345 |
| O'qituvchi | nodira | 12345 |
| Talaba | dilnoza, jasur (KI-21), madina, sardor (AT-22) | 12345 |

Haqiqiy foydalanishdan oldin parollarni almashtiring.
Namunaviy ma'lumotlarni o'chirib, toza tizim boshlash uchun `data/universitet.db` faylini o'chiring
va `data/database.py` dagi `_namuna(conn)` chaqiruvini olib tashlab, admin foydalanuvchini qo'lda qo'shing.

## Kim nima qila oladi

- **Talaba:** bugungi darslar, haftalik jadval, fanlar bo'yicha baholar va GPA, davomat foizi, topshiriqlarni "bajarildi" deb belgilash, shaxsiy eslatmalar (o'z muddatlari), HEMIS portalidan o'z fanlari, jadvali va davomatini olib kelish.
- **O'qituvchi:** davomat olish, guruh davomati hisoboti, baho qo'yish (joriy 30 + oraliq 20 + yakuniy 50), baholar va davomatni Excel (.xlsx) ga yuklab olish, topshiriq berish.
- **Administrator:** foydalanuvchilar, guruhlar, fanlar va dars jadvalini boshqarish.

## HEMIS bilan bog'lanish

Talaba **HEMIS ma'lumotlarim** sahifasida o'z universitetining portal manzilini (masalan, `https://student.tuit.uz`),
HEMIS login va parolini kiritadi. Ilova portalning REST yo'llaridan foydalanadi:
`/rest/v1/auth/login`, `/rest/v1/education/subjects`, `/education/schedule`, `/education/attendance`.
Parol saqlanmaydi; olingan ma'lumotlarning nusxasi faqat mahalliy bazaga yoziladi.
HEMIS versiyalari farq qilishi mumkin; biror ma'lumot chiqmasa, sahifadagi "Texnik ma'lumot" bo'limini tekshiring.

## Arxitektura

| Qatlam | Papka | Vazifasi |
|---|---|---|
| Taqdimot | `templates/`, `static/`, `web/` | Sahifalar, marshrutlar, rol tekshiruvi |
| Biznes-mantiq | `services/` | Qoidalar: baholash, GPA, davomat, ruxsatlar |
| Ma'lumotlarga kirish | `repositories/` | Faqat SQL so'rovlar |
| Ma'lumotlar | `data/database.py` | SQLite bazasi va jadvallar |
| Integratsiya | `integratsiya/` | Tashqi tizim (HEMIS) bilan bog'lanish |

Barcha universitet qoidalari `services/qoidalar.py` faylida: baholash chegaralari, ball turlari, davomat chegarasi (75%).

## Xavfsizlik

- Parollar ochiq emas, xesh ko'rinishida saqlanadi (werkzeug).
- Har bir sahifa rolni tekshiradi; o'qituvchi faqat o'z fanlarini ko'radi.
- Formalar CSRF tokeni bilan himoyalangan; SQL so'rovlar parametrlangan.

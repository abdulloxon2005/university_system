# Serverga joylash

Talab: Linux VPS (Ubuntu), Docker + Docker Compose, Nginx, domen (A yozuvi server IP'siga qaragan), 80/443 portlar ochiq.

## 1. Fayllarni serverga ko'chirish
`venv/`, `data/universitet.db`, `data/maxfiy.key` fayllarini **ko'chirmang** (`.dockerignore` ularni baribir olmaydi).

```
scp -r universitet-tizimi user@SERVER:/opt/universitet
```

## 2. Sozlash
```
cd /opt/universitet
cp .env.example .env
nano .env        # UNIV_SECRET_KEY va UNIV_ADMIN_PAROL ni to'ldiring
```

## 3. Ishga tushirish
```
docker compose up -d --build
docker compose logs -f app
```
Ilova faqat `127.0.0.1:8000` da ochiladi.

## 3a. Nginx
```
sudo cp nginx.conf.example /etc/nginx/sites-available/universitet
sudo cp univ_proxy.conf.example /etc/nginx/univ_proxy.conf
sudo nano /etc/nginx/sites-available/universitet     # DOMEN ni almashtiring
sudo ln -s /etc/nginx/sites-available/universitet /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d DOMEN                         # HTTPS
```
Brauzerda `https://DOMEN` ni oching, `UNIV_ADMIN_LOGIN` / `UNIV_ADMIN_PAROL` bilan kiring.
Productionda sinov foydalanuvchilar (aliyev, dilnoza...) **yaratilmaydi**; o'qituvchi va talabalarni admin panelidan qo'shing.

## Zaxira nusxa (muhim)
Baza `db` volume'da. Kuniga kamida bir marta nusxa oling:
```
docker compose exec app python -c "import sqlite3,os; s=sqlite3.connect(os.environ['UNIV_DB_PATH']); d=sqlite3.connect('/data/zaxira.db'); s.backup(d)"
docker compose cp app:/data/zaxira.db ./zaxira-$(date +%F).db
```

## Yangilash
```
docker compose up -d --build
```

## Docker'siz (systemd) variant
```
python3 -m venv venv && venv/bin/pip install -r requirements.txt
UNIV_REJIM=production UNIV_SECRET_KEY=... UNIV_ADMIN_PAROL=... \
  venv/bin/gunicorn wsgi:app --bind 127.0.0.1:8000 --workers 2 --threads 4
```
Nginx sozlamasi yuqoridagi 3a bo'limdagidek.

## Cheklovlar
- SQLite kichik/o'rta yuklama uchun yetarli; yuzlab bir vaqtdagi foydalanuvchi bo'lsa PostgreSQL'ga o'tish kerak.
- Ilovaning o'zida brute-force himoyasi yo'q; nginx.conf.example da `/kirish` uchun so'rovlar chegarasi qo'yilgan.

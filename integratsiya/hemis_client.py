"""
INTEGRATSIYA QATLAMI: tashqi tizim — HEMIS talabalar portali.
Bu fayl faqat HEMIS bilan "gaplashadi": so'rov yuboradi va JSON qaytaradi.
Qoidalar va ma'lumotni qayta ishlash — services/hemis_service.py da.
"""
import json
import ssl
import urllib.error
import urllib.request
from urllib.parse import urlencode, urlparse

VAQT_CHEGARASI = 25  # soniya


class HemisXato(Exception):
    """HEMIS bilan bog'lanishdagi xato (foydalanuvchiga ko'rsatiladi)."""


def portal_manzili(matn):
    """Foydalanuvchi kiritgan manzilni tekshiradi: https://student.universitet.uz"""
    matn = (matn or "").strip().rstrip("/")
    if not matn.startswith(("http://", "https://")):
        matn = "https://" + matn
    url = urlparse(matn)
    if not url.hostname or "." not in url.hostname:
        raise HemisXato("Portal manzili noto‘g‘ri. Masalan: https://student.tuit.uz")
    _ichki_manzilni_rad_et(url.hostname)
    return f"https://{url.hostname}"


def _ichki_manzilni_rad_et(host):
    """SSRF himoyasi: server ichki tarmoq/localhost manzillariga so'rov yubormasin."""
    import ipaddress
    import socket
    try:
        manzillar = {a[4][0] for a in socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)}
    except socket.gaierror:
        raise HemisXato("Portal manzili topilmadi. Yozilishini tekshiring.")
    for m in manzillar:
        ip = ipaddress.ip_address(m.split("%")[0])
        if not ip.is_global:
            raise HemisXato("Bu manzilga ulanishga ruxsat yo‘q.")


def _sorov(url, token=None, body=None):
    sarlavhalar = {"Accept": "application/json", "User-Agent": "UniversitetAT/1.0"}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        sarlavhalar["Content-Type"] = "application/json"
    if token:
        sarlavhalar["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=sarlavhalar, method="POST" if body is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=VAQT_CHEGARASI, context=ssl.create_default_context()) as javob:
            matn = javob.read().decode("utf-8", "replace")
            holat = javob.status
    except urllib.error.HTTPError as e:
        matn = e.read().decode("utf-8", "replace")
        holat = e.code
    except urllib.error.URLError as e:
        raise HemisXato(f"Portalga ulanib bo‘lmadi. Internetni va manzilni tekshiring. ({e.reason})")
    except TimeoutError:
        raise HemisXato("Portal javob bermadi (vaqt tugadi). Keyinroq urinib ko‘ring.")
    try:
        js = json.loads(matn)
    except ValueError:
        raise HemisXato(f"Portal JSON emas, boshqa sahifa qaytardi (HTTP {holat}). Manzil to‘g‘rimi?")
    return holat, js


def kirish(portal, login, parol):
    """Login va parol bilan kirib, token qaytaradi. Parol hech qayerda saqlanmaydi."""
    holat, js = _sorov(f"{portal}/rest/v1/auth/login", body={"login": login, "password": parol})
    data = js.get("data") if isinstance(js, dict) else None
    token = (data or {}).get("token") if isinstance(data, dict) else None
    token = token or (js.get("token") if isinstance(js, dict) else None)
    if holat >= 400 or not token:
        sabab = js.get("error") or js.get("message") if isinstance(js, dict) else None
        raise HemisXato("HEMIS login yoki parol noto‘g‘ri." + (f" ({sabab})" if sabab else ""))
    return token


def royxat(portal, token, yol, maksimal_sahifa=10):
    """Ro'yxatni oladi; sahifalangan bo'lsa, barcha sahifalarni yig'adi."""
    elementlar = []
    for sahifa in range(1, maksimal_sahifa + 1):
        holat, js = _sorov(f"{portal}/rest/v1/{yol}?{urlencode({'page': sahifa, 'limit': 200})}", token=token)
        if holat == 401:
            raise HemisXato("HEMIS sessiyasi tugadi. Qaytadan kiring.")
        if holat >= 400:
            raise HemisXato(f"HEMIS '{yol}' ma’lumotini bermadi (HTTP {holat}).")
        data = js.get("data", js) if isinstance(js, dict) else js
        sahifalash = None
        if isinstance(data, dict):
            sahifalash = data.get("pagination") or js.get("pagination")
            data = data.get("items", data.get("data", []))
        if not isinstance(data, list):
            data = []
        elementlar.extend(data)
        if not sahifalash or sahifa >= int(sahifalash.get("pageCount") or sahifalash.get("page_count") or 1):
            break
    return elementlar

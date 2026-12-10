"""REPOSITORY: HEMIS'dan olingan ma'lumotlarning nusxasi (kesh). Faqat SQL."""
import json

from data.database import get_connection


def olish(user_id):
    with get_connection() as c:
        r = c.execute("SELECT * FROM hemis_kesh WHERE user_id = ?", (user_id,)).fetchone()
    if not r:
        return None
    return {"portal": r["portal"], "yangilangan": r["yangilangan"], **json.loads(r["malumot"])}


def saqlash(user_id, portal, malumot, vaqt):
    with get_connection() as c:
        c.execute(
            "INSERT INTO hemis_kesh (user_id, portal, malumot, yangilangan) VALUES (?, ?, ?, ?) "
            "ON CONFLICT (user_id) DO UPDATE SET portal = excluded.portal, malumot = excluded.malumot, "
            "yangilangan = excluded.yangilangan",
            (user_id, portal, json.dumps(malumot, ensure_ascii=False), vaqt),
        )


def ochirish(user_id):
    with get_connection() as c:
        c.execute("DELETE FROM hemis_kesh WHERE user_id = ?", (user_id,))

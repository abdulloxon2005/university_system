FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    UNIV_REJIM=production \
    UNIV_DB_PATH=/data/universitet.db

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN useradd -m app && mkdir /data && chown app /data
USER app
VOLUME /data

EXPOSE 8000
# SQLite uchun 2 worker + thread yetarli; ko'proq kerak bo'lsa PostgreSQL'ga o'tish kerak
CMD ["gunicorn", "wsgi:app", "--bind", "0.0.0.0:8000", "--workers", "2", "--threads", "4", "--timeout", "60", "--access-logfile", "-"]

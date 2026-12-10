@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Universitet axborot tizimi

if not exist "venv\Scripts\python.exe" (
    echo Birinchi ishga tushirish: kerakli kutubxonalar o'rnatilmoqda...
    python -m venv venv || (echo Python topilmadi. Uni python.org saytidan o'rnating. & pause & exit /b)
    "venv\Scripts\python.exe" -m pip install -r requirements.txt || (echo O'rnatishda xato. Internetni tekshiring. & pause & exit /b)
)

start "" cmd /c "timeout /t 3 >nul & start http://127.0.0.1:5000"
echo.
echo  Ilova ishga tushdi: http://127.0.0.1:5000
echo  Brauzer 3 soniyadan keyin o'zi ochiladi.
echo  Ilovani to'xtatish uchun shu qora oynani yoping.
echo.
"venv\Scripts\python.exe" app.py
pause

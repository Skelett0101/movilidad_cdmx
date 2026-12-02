@echo off
REM Prepara el entorno en Windows: crea venv, instala librerias y crea .env
python -m venv venv
call venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
if not exist .env copy .env.example .env
echo.
echo Listo. Siguientes pasos:
echo   1. Abre .env y escribe tu contrasena de MySQL en DB_PASSWORD
echo   2. python database\importar_bd.py
echo   3. python manage.py runserver

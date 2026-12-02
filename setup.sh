#!/usr/bin/env bash
# Prepara el entorno en Linux/Mac: crea venv, instala librerias y crea .env
set -e
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
[ -f .env ] || cp .env.example .env
echo
echo "Listo. Siguientes pasos:"
echo "  1. Abre .env y escribe tu contraseña de MySQL en DB_PASSWORD"
echo "  2. python database/importar_bd.py"
echo "  3. python manage.py runserver"

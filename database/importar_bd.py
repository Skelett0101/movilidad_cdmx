"""Importa database/movilidad_db.sql en tu MySQL local (sin necesitar el comando `mysql`).

Uso (con el entorno activo, desde la raíz del proyecto):
    python database/importar_bd.py

Lee usuario/contraseña de tu archivo .env. Borra y vuelve a crear la BD movilidad_db.
"""
import os
import sys
from pathlib import Path

import pymysql
from dotenv import load_dotenv
from pymysql.constants import CLIENT

RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ / '.env')

try:
    conexion = pymysql.connect(
        host=os.environ.get('DB_HOST', '127.0.0.1'),
        port=int(os.environ.get('DB_PORT', '3306')),
        user=os.environ.get('DB_USER', 'root'),
        password=os.environ.get('DB_PASSWORD', ''),
        charset='utf8mb4',
        client_flag=CLIENT.MULTI_STATEMENTS,
    )
except pymysql.err.OperationalError as e:
    sys.exit(f'No pude conectar a MySQL: {e}\nRevisa que MySQL esté encendido y que tu .env tenga el usuario y la contraseña correctos.')

nombre = os.environ.get('DB_NAME', 'movilidad_db')
sql = (Path(__file__).parent / 'movilidad_db.sql').read_text(encoding='utf-8')

with conexion.cursor() as cur:
    cur.execute(f'DROP DATABASE IF EXISTS `{nombre}`')
    cur.execute(sql)
    while cur.nextset():
        pass
conexion.commit()
conexion.close()
print(f'Listo: la base de datos "{nombre}" quedó cargada con los usuarios de prueba.')

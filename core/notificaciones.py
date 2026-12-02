"""Notificaciones entre departamentos como archivos JSON.

Cada departamento tiene un buzón:  notificaciones/<para>/<archivo>.json
El JSON dice de quién es, para quién es y trae 'datos' libres (cada depto pone lo suyo).
"""
import json
import uuid
from datetime import datetime
from pathlib import Path

from django.conf import settings

BASE = Path(settings.BASE_DIR) / 'notificaciones'


def enviar(de, para, asunto, datos=None):
    carpeta = BASE / para
    carpeta.mkdir(parents=True, exist_ok=True)
    ahora = datetime.now()
    msg = {
        'id': uuid.uuid4().hex[:8],
        'de': de,
        'para': para,
        'fecha': ahora.isoformat(timespec='seconds'),
        'asunto': asunto,
        'leida': False,
        'datos': datos or {},
    }
    nombre = f"{ahora:%Y%m%d_%H%M%S}_{de}_a_{para}_{msg['id']}.json"
    (carpeta / nombre).write_text(json.dumps(msg, ensure_ascii=False, indent=2), encoding='utf-8')
    return msg


def leer(depto):
    """Devuelve los mensajes del buzón de `depto`, del más nuevo al más viejo."""
    carpeta = BASE / depto
    if not carpeta.exists():
        return []
    mensajes = []
    for archivo in sorted(carpeta.glob('*.json'), reverse=True):
        m = json.loads(archivo.read_text(encoding='utf-8'))
        m['archivo'] = archivo.name
        mensajes.append(m)
    return mensajes


def marcar_leida(depto, archivo):
    ruta = BASE / depto / Path(archivo).name   # Path(...).name evita rutas maliciosas
    if ruta.exists():
        m = json.loads(ruta.read_text(encoding='utf-8'))
        m['leida'] = True
        ruta.write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding='utf-8')

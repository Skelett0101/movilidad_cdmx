"""Almacén de Mantenimiento de flota en archivos JSON.

El equipo no puede agregar tablas a la base compartida, así que los datos del
departamento no viven en MySQL: se guardan en archivos dentro de esta misma
carpeta (banco/*.json). La primera vez que se usa un archivo se crea solo con
datos de ejemplo, de modo que el módulo funciona sin tocar la base de datos y
sin migraciones.

Lo único que se consulta de MySQL es rh_empleado (Recursos humanos), que ya
existe, y sólo para poner nombre al operador de la unidad y al responsable.
"""
from __future__ import annotations

import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

BANCO = Path(__file__).resolve().parent / 'banco'


# --- Conversiones ------------------------------------------------------------

def _dinero(valor, por_defecto='0'):
    return Decimal(str(valor if valor not in (None, '') else por_defecto)).quantize(Decimal('0.01'))


def _fecha(valor):
    return date.fromisoformat(valor) if valor else None


def _fecha_hora(valor):
    """Fecha y hora con zona, para poder compararlas entre sí."""
    if not valor:
        return None
    from django.utils import timezone
    momento = datetime.fromisoformat(valor)
    if timezone.is_naive(momento):
        momento = timezone.make_aware(momento)
    return momento


class Registro:
    """Base de los registros: sabe pasarse a JSON y volver de JSON."""

    campos: tuple = ()
    dinero: tuple = ()
    fechas: tuple = ()
    horas: tuple = ()

    def a_dict(self):
        datos = {}
        for campo in self.campos:
            valor = getattr(self, campo)
            if isinstance(valor, Decimal):
                valor = float(valor)
            elif isinstance(valor, (datetime, date)):
                valor = valor.isoformat()
            datos[campo] = valor
        return datos

    @classmethod
    def de_dict(cls, datos):
        registro = cls()
        for campo in cls.campos:
            valor = datos.get(campo)
            if campo in cls.dinero:
                valor = _dinero(valor)
            elif campo in cls.fechas:
                valor = _fecha(valor)
            elif campo in cls.horas:
                valor = _fecha_hora(valor)
            setattr(registro, campo, '' if valor is None and not (
                campo in cls.dinero or campo in cls.fechas or campo in cls.horas) else valor)
        return registro

    def __repr__(self):
        return f'<{type(self).__name__} {self.a_dict()}>'


# --- Empleados (rh_empleado, ya existe en la base) ---------------------------

def empleado(identificador):
    """Empleado de Recursos humanos, o None si no hay."""
    if not identificador:
        return None
    from recursos_humanos.logica.models import Empleado
    return Empleado.objects.filter(pk=identificador).first()


# --- Registros del departamento ---------------------------------------------

class Unidad(Registro):
    campos = ('numero_economico', 'tipo', 'linea', 'modelo', 'estatus',
              'operador_id', 'kilometraje')

    def __str__(self):
        return self.numero_economico

    @property
    def operador(self):
        return empleado(self.operador_id)


class Material(Registro):
    campos = ('clave', 'nombre', 'unidad', 'existencia', 'minimo', 'costo_unitario')
    dinero = ('costo_unitario',)

    def __str__(self):
        return f'{self.clave} · {self.nombre}'


class Linea(Registro):
    """Material cargado a una orden."""
    campos = ('id', 'folio', 'clave', 'cantidad', 'costo_unitario', 'total', 'fecha')
    dinero = ('costo_unitario', 'total')
    horas = ('fecha',)

    def __str__(self):
        return f'{self.folio} · {self.clave} x{self.cantidad}'

    @property
    def material(self):
        return material(self.clave)


class Orden(Registro):
    campos = ('folio', 'unidad_id', 'origen', 'origen_asunto', 'linea', 'estacion',
              'falla', 'medio', 'importancia', 'tipo', 'estatus', 'responsable_id',
              'presupuesto', 'mano_obra', 'fecha_reporte', 'fecha_compromiso',
              'fecha_entrega', 'notas', 'usuario')
    dinero = ('presupuesto', 'mano_obra')
    fechas = ('fecha_compromiso', 'fecha_entrega')
    horas = ('fecha_reporte',)

    def __str__(self):
        return f'{self.folio} · {self.unidad_id}'

    @property
    def unidad(self):
        return unidad(self.unidad_id)

    @property
    def responsable(self):
        return empleado(self.responsable_id)


class Movimiento(Registro):
    campos = ('id', 'tipo', 'clave', 'cantidad', 'costo_unitario', 'folio', 'usuario', 'fecha')
    dinero = ('costo_unitario',)
    horas = ('fecha',)

    def __str__(self):
        return f'{self.tipo} {self.cantidad} {self.clave}'

    @property
    def material(self):
        return material(self.clave)


class Paso(Registro):
    """Renglón de la bitácora de una orden."""
    campos = ('id', 'folio', 'fecha', 'usuario', 'estatus', 'nota')
    horas = ('fecha',)

    def __str__(self):
        return f'{self.folio} · {self.estatus}'


# --- Archivos ----------------------------------------------------------------

_CLASES = {
    'unidades': Unidad,
    'materiales': Material,
    'ordenes': Orden,
    'lineas': Linea,
    'movimientos': Movimiento,
    'bitacora': Paso,
}

# Datos de ejemplo que se siembran la primera vez (no hay base de datos).
_SEMILLAS = {
    'unidades': [
        {'numero_economico': 'B-118', 'tipo': 'autobus', 'linea': '6', 'modelo': 'Volvo 7900',
         'estatus': 'disponible', 'operador_id': None, 'kilometraje': 96500},
        {'numero_economico': 'BI-012', 'tipo': 'bici', 'linea': '1', 'modelo': 'Bici urbana',
         'estatus': 'disponible', 'operador_id': None, 'kilometraje': 0},
        {'numero_economico': 'C-045', 'tipo': 'cabina', 'linea': '4', 'modelo': 'Nissan NV350',
         'estatus': 'disponible', 'operador_id': None, 'kilometraje': 48200},
        {'numero_economico': 'T-204', 'tipo': 'tren', 'linea': '3', 'modelo': 'NM-07',
         'estatus': 'disponible', 'operador_id': 3, 'kilometraje': 184000},
        {'numero_economico': 'T-210', 'tipo': 'tren', 'linea': '3', 'modelo': 'NM-07',
         'estatus': 'en_taller', 'operador_id': None, 'kilometraje': 201500},
    ],
    'materiales': [
        {'clave': 'MAT-001', 'nombre': 'Balata de freno', 'unidad': 'pza',
         'existencia': 8, 'minimo': 10, 'costo_unitario': 450.0},
        {'clave': 'MAT-002', 'nombre': 'Filtro de aceite', 'unidad': 'pza',
         'existencia': 20, 'minimo': 5, 'costo_unitario': 180.5},
        {'clave': 'MAT-003', 'nombre': 'Aceite hidráulico', 'unidad': 'litro',
         'existencia': 4, 'minimo': 12, 'costo_unitario': 95.0},
        {'clave': 'MAT-004', 'nombre': 'Llanta', 'unidad': 'pza',
         'existencia': 6, 'minimo': 4, 'costo_unitario': 3200.0},
        {'clave': 'MAT-005', 'nombre': 'Kit de válvulas', 'unidad': 'juego',
         'existencia': 2, 'minimo': 3, 'costo_unitario': 1850.0},
        {'clave': 'MAT-006', 'nombre': 'Proyector LED', 'unidad': 'pza',
         'existencia': 9, 'minimo': 4, 'costo_unitario': 780.0},
    ],
    'ordenes': [
        {'folio': 'FL-2026-0001', 'unidad_id': 'T-204', 'origen': '', 'origen_asunto': '',
         'linea': '3', 'estacion': 'Hidalgo', 'falla': 'Ruido al frenar y balatas al límite',
         'medio': 'radio', 'importancia': 'alta', 'tipo': 'correctivo', 'estatus': 'entregado',
         'responsable_id': 4, 'presupuesto': 8000.0, 'mano_obra': 1200.0,
         'fecha_reporte': '2026-11-20T09:15:00', 'fecha_compromiso': '2026-11-24',
         'fecha_entrega': '2026-11-25',
         'notas': 'Se cambió balata y filtro; prueba de frenado satisfactoria.', 'usuario': 'flota'},
        {'folio': 'FL-2026-0002', 'unidad_id': 'B-118', 'origen': '', 'origen_asunto': '',
         'linea': '6', 'estacion': 'Rosario', 'falla': 'Vibración en la suspensión delantera',
         'medio': 'telefono', 'importancia': 'media', 'tipo': 'preventivo', 'estatus': 'en_proceso',
         'responsable_id': 4, 'presupuesto': 4500.0, 'mano_obra': 0.0,
         'fecha_reporte': '2026-12-01T08:00:00', 'fecha_compromiso': '2026-12-06',
         'fecha_entrega': None, 'notas': '', 'usuario': 'flota'},
    ],
    'lineas': [
        {'id': 1, 'folio': 'FL-2026-0001', 'clave': 'MAT-001', 'cantidad': 2,
         'costo_unitario': 450.0, 'total': 900.0, 'fecha': '2026-11-21T10:30:00'},
        {'id': 2, 'folio': 'FL-2026-0001', 'clave': 'MAT-002', 'cantidad': 1,
         'costo_unitario': 180.5, 'total': 180.5, 'fecha': '2026-11-21T10:30:00'},
    ],
    'movimientos': [
        {'id': 1, 'tipo': 'salida', 'clave': 'MAT-001', 'cantidad': 2, 'costo_unitario': 450.0,
         'folio': 'FL-2026-0001', 'usuario': 'flota', 'fecha': '2026-11-21T10:30:00'},
        {'id': 2, 'tipo': 'salida', 'clave': 'MAT-002', 'cantidad': 1, 'costo_unitario': 180.5,
         'folio': 'FL-2026-0001', 'usuario': 'flota', 'fecha': '2026-11-21T10:30:00'},
    ],
    'bitacora': [
        {'id': 1, 'folio': 'FL-2026-0001', 'fecha': '2026-11-20T09:15:00', 'usuario': 'flota',
         'estatus': 'recibido', 'nota': 'Reporte recibido por radio y abierto como orden de trabajo.'},
        {'id': 2, 'folio': 'FL-2026-0001', 'fecha': '2026-11-20T11:00:00', 'usuario': 'flota',
         'estatus': 'programado', 'nota': 'Se asigna al técnico Miguel Torres Lara.'},
        {'id': 3, 'folio': 'FL-2026-0001', 'fecha': '2026-11-22T16:40:00', 'usuario': 'flota',
         'estatus': 'terminado', 'nota': 'Se cambió la balata; prueba de frenado satisfactoria.'},
        {'id': 4, 'folio': 'FL-2026-0001', 'fecha': '2026-11-25T12:10:00', 'usuario': 'flota',
         'estatus': 'entregado', 'nota': 'Unidad entregada con hoja firmada.'},
        {'id': 5, 'folio': 'FL-2026-0002', 'fecha': '2026-12-01T08:00:00', 'usuario': 'flota',
         'estatus': 'recibido', 'nota': 'Reporte recibido por teléfono y abierto como orden de trabajo.'},
        {'id': 6, 'folio': 'FL-2026-0002', 'fecha': '2026-12-02T09:30:00', 'usuario': 'flota',
         'estatus': 'en_proceso', 'nota': 'Se revisa suspensión; se pide kit de válvulas.'},
    ],
}


def _ruta(nombre):
    return BANCO / f'{nombre}.json'


def leer_archivo(nombre):
    """Devuelve la lista de registros del archivo, creándolo con ejemplos si falta."""
    clase = _CLASES[nombre]
    ruta = _ruta(nombre)
    if ruta.exists():
        try:
            crudos = json.loads(ruta.read_text(encoding='utf-8'))
        except (json.JSONDecodeError, OSError):
            crudos = None
        if isinstance(crudos, list):
            return [clase.de_dict(datos) for datos in crudos]
    registros = [clase.de_dict(datos) for datos in _SEMILLAS.get(nombre, [])]
    guardar_archivo(nombre, registros)
    return registros


def guardar_archivo(nombre, registros):
    BANCO.mkdir(parents=True, exist_ok=True)
    ruta = _ruta(nombre)
    temporal = ruta.with_suffix('.tmp')
    texto = json.dumps([registro.a_dict() for registro in registros], ensure_ascii=False, indent=2)
    temporal.write_text(texto, encoding='utf-8')
    temporal.replace(ruta)


def _siguiente_id(registros):
    return max((registro.id or 0 for registro in registros), default=0) + 1


# --- API que usa el departamento ---------------------------------------------

def unidades():
    return sorted(leer_archivo('unidades'), key=lambda u: u.numero_economico)


def unidad(numero):
    numero = (numero or '').strip().upper()
    return next((u for u in leer_archivo('unidades') if u.numero_economico == numero), None)


def guardar_unidad(actual):
    registros = leer_archivo('unidades')
    for indice, registro in enumerate(registros):
        if registro.numero_economico == actual.numero_economico:
            registros[indice] = actual
            break
    else:
        registros.append(actual)
    guardar_archivo('unidades', registros)
    return actual


def materiales():
    return sorted(leer_archivo('materiales'), key=lambda m: m.nombre)


def material(clave):
    clave = (clave or '').strip().upper()
    return next((m for m in leer_archivo('materiales') if m.clave == clave), None)


def guardar_material(actual):
    registros = leer_archivo('materiales')
    for indice, registro in enumerate(registros):
        if registro.clave == actual.clave:
            registros[indice] = actual
            break
    else:
        registros.append(actual)
    guardar_archivo('materiales', registros)
    return actual


def ordenes():
    return sorted(leer_archivo('ordenes'),
                  key=lambda o: o.fecha_reporte.timestamp() if o.fecha_reporte else 0,
                  reverse=True)


def orden(folio):
    folio = (folio or '').strip()
    return next((o for o in leer_archivo('ordenes') if o.folio == folio), None)


def guardar_orden(actual):
    registros = leer_archivo('ordenes')
    for indice, registro in enumerate(registros):
        if registro.folio == actual.folio:
            registros[indice] = actual
            break
    else:
        registros.append(actual)
    guardar_archivo('ordenes', registros)
    return actual


def lineas(folio=None):
    registros = leer_archivo('lineas')
    if folio is not None:
        registros = [linea for linea in registros if linea.folio == folio]
    return sorted(registros, key=lambda linea: linea.id or 0)


def nueva_linea(folio, material_obj, cantidad, fecha):
    registros = leer_archivo('lineas')
    linea = Linea.de_dict({
        'id': _siguiente_id(registros),
        'folio': folio,
        'clave': material_obj.clave,
        'cantidad': cantidad,
        'costo_unitario': float(material_obj.costo_unitario),
        'total': float(material_obj.costo_unitario) * cantidad,
        'fecha': fecha.isoformat(),
    })
    registros.append(linea)
    guardar_archivo('lineas', registros)
    return linea


def borrar_linea(identificador):
    registros = [linea for linea in leer_archivo('lineas') if linea.id != identificador]
    guardar_archivo('lineas', registros)


def movimientos():
    return sorted(leer_archivo('movimientos'),
                  key=lambda m: m.fecha.timestamp() if m.fecha else 0,
                  reverse=True)


def nuevo_movimiento(tipo, material_obj, cantidad, costo_unitario, folio, usuario, fecha):
    registros = leer_archivo('movimientos')
    movimiento = Movimiento.de_dict({
        'id': _siguiente_id(registros),
        'tipo': tipo,
        'clave': material_obj.clave,
        'cantidad': cantidad,
        'costo_unitario': float(costo_unitario),
        'folio': folio or '',
        'usuario': usuario or '',
        'fecha': fecha.isoformat(),
    })
    registros.append(movimiento)
    guardar_archivo('movimientos', registros)
    return movimiento


def pasos(folio=None):
    registros = leer_archivo('bitacora')
    if folio is not None:
        registros = [paso for paso in registros if paso.folio == folio]
    return sorted(registros, key=lambda paso: paso.fecha.timestamp() if paso.fecha else 0)


def nuevo_paso(folio, fecha, usuario, estatus, nota):
    registros = leer_archivo('bitacora')
    paso = Paso.de_dict({
        'id': _siguiente_id(registros),
        'folio': folio,
        'fecha': fecha.isoformat(),
        'usuario': usuario or '',
        'estatus': estatus or '',
        'nota': nota or '',
    })
    registros.append(paso)
    guardar_archivo('bitacora', registros)
    return paso

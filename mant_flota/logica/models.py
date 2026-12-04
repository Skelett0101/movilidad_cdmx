"""Mantenimiento de flota — datos en memoria (sin SQL).

Los registros viven únicamente mientras el servidor está encendido. Al reiniciar
se recargan los datos iniciales (banco/*.json). No se usan tablas flota_*.
"""
import json
import os
from datetime import datetime, date
from decimal import Decimal

BASE_DIR = os.path.dirname(__file__)
BANCO_DIR = os.path.join(BASE_DIR, 'banco')


def _load_json(nombre):
    ruta = os.path.join(BANCO_DIR, nombre)
    if not os.path.exists(ruta):
        return []
    with open(ruta, encoding='utf-8') as archivo:
        return json.load(archivo)


def _parse_dt(valor):
    if not valor:
        return None
    texto = str(valor)
    try:
        return datetime.fromisoformat(texto)
    except ValueError:
        try:
            return datetime.strptime(texto, '%Y-%m-%dT%H:%M:%S%z')
        except ValueError:
            return None


def _parse_date(valor):
    if not valor:
        return None
    try:
        return date.fromisoformat(str(valor))
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Clases (equivalentes a los antiguos modelos, pero sin base de datos)
# ---------------------------------------------------------------------------

class Empleado:
    def __init__(self, id, numero_empleado, nombre, apellidos, puesto, area,
                 ingreso=None, salario=0, estatus='activo'):
        self.id = int(id)
        self.numero_empleado = numero_empleado
        self.nombre = nombre
        self.apellidos = apellidos
        self.puesto = puesto
        self.area = area
        self.ingreso = ingreso
        self.salario = salario
        self.estatus = estatus

    @property
    def pk(self):
        return self.id

    @property
    def nombre_completo(self):
        return '{} {}'.format(self.nombre, self.apellidos).strip()


class Unidad:
    def __init__(self, numero_economico, tipo, linea='', modelo='',
                 estatus='disponible', operador=None, kilometraje=0):
        self.numero_economico = numero_economico
        self.tipo = tipo
        self.linea = linea
        self.modelo = modelo
        self.estatus = estatus
        self.operador = operador
        self.kilometraje = int(kilometraje or 0)

    @property
    def pk(self):
        return self.numero_economico

    @property
    def unidad_id(self):
        return self.numero_economico


class Material:
    def __init__(self, clave, nombre, unidad='pza', existencia=0, minimo=0,
                 costo_unitario=0):
        self.clave = clave
        self.nombre = nombre
        self.unidad = unidad
        self.existencia = int(existencia or 0)
        self.minimo = int(minimo or 0)
        self.costo_unitario = Decimal(str(costo_unitario or 0))


class OrdenMaterial:
    _seq = [0]

    def __init__(self, orden, clave, cantidad, costo_unitario, total, fecha, id=None):
        if id is None:
            OrdenMaterial._seq[0] += 1
            id = OrdenMaterial._seq[0]
        self.id = id
        self.orden = orden
        self.clave = clave
        self.cantidad = int(cantidad or 0)
        self.costo_unitario = Decimal(str(costo_unitario or 0))
        self.total = Decimal(str(total or 0))
        self.fecha = fecha

    @property
    def pk(self):
        return self.id


class Movimiento:
    _seq = [0]

    def __init__(self, tipo, clave, cantidad, costo_unitario, folio='', usuario='',
                 fecha=None, id=None):
        if id is None:
            Movimiento._seq[0] += 1
            id = Movimiento._seq[0]
        self.id = id
        self.tipo = tipo
        self.clave = clave
        self.cantidad = int(cantidad or 0)
        self.costo_unitario = Decimal(str(costo_unitario or 0))
        self.folio = folio or ''
        self.usuario = usuario or ''
        self.fecha = fecha

    @property
    def pk(self):
        return self.id


class Bitacora:
    def __init__(self, orden, fecha, usuario, estatus, nota):
        self.orden = orden
        self.fecha = fecha
        self.usuario = usuario or ''
        self.estatus = estatus or ''
        self.nota = nota or ''


class Orden:
    def __init__(self, folio, unidad, origen='', origen_asunto='', linea='',
                 estacion='', falla='', medio='', importancia='', tipo='',
                 estatus='recibido', responsable=None, presupuesto=0,
                 mano_obra=0, fecha_reporte=None, fecha_compromiso=None,
                 fecha_entrega=None, notas='', usuario=''):
        self.folio = folio
        self.unidad = unidad
        self.origen = origen or ''
        self.origen_asunto = origen_asunto or ''
        self.linea = linea or ''
        self.estacion = estacion or ''
        self.falla = falla or ''
        self.medio = medio or ''
        self.importancia = importancia or ''
        self.tipo = tipo or ''
        self.estatus = estatus or 'recibido'
        self.responsable = responsable
        self.presupuesto = Decimal(str(presupuesto or 0))
        self.mano_obra = Decimal(str(mano_obra or 0))
        self.fecha_reporte = fecha_reporte
        self.fecha_compromiso = fecha_compromiso
        self.fecha_entrega = fecha_entrega
        self.notas = notas or ''
        self.usuario = usuario or ''
        self.materiales = []
        self.bitacora = []

    @property
    def pk(self):
        return self.folio

    @property
    def unidad_id(self):
        return self.unidad.numero_economico if self.unidad else ''

    @property
    def responsable_id(self):
        return self.responsable.id if self.responsable else None


# ---------------------------------------------------------------------------
# Almacen en memoria
# ---------------------------------------------------------------------------

EMPLEADOS = []
UNIDADES = []
MATERIALES = []
ORDENES = []
MOVIMIENTOS = []


def _empleado_por_id(valor):
    for empleado in EMPLEADOS:
        if empleado.id == int(valor) if str(valor).isdigit() else False:
            return empleado
    return None


def cargar_seed():
    """Carga los datos iniciales (una sola vez)."""
    global EMPLEADOS, UNIDADES, MATERIALES, ORDENES, MOVIMIENTOS
    EMPLEADOS = []
    UNIDADES = []
    MATERIALES = []
    ORDENES = []
    MOVIMIENTOS = []

    # Empleados (precargados desde los datos de ejemplo de RH)
    datos_empleados = [
        (1, 'E-001', 'Laura', 'Méndez Ríos', 'Jefa de Recursos Humanos', 'Recursos humanos', '2019-03-04', 38000.00, 'activo'),
        (2, 'E-002', 'Carlos', 'Hernández Soto', 'Analista de nómina', 'Recursos humanos', '2021-06-14', 22000.00, 'activo'),
        (3, 'E-003', 'Ana', 'Gutiérrez Pérez', 'Operadora de tren', 'Personal operativo', '2020-01-20', 18500.00, 'activo'),
        (4, 'E-004', 'Miguel', 'Torres Lara', 'Técnico de mantenimiento', 'Mantenimiento de flota', '2018-09-10', 24000.00, 'activo'),
        (5, 'E-005', 'Sofía', 'Ramírez Cruz', 'Ingeniera de proyectos', 'Ingeniería y proyectos', '2022-02-01', 32000.00, 'activo'),
        (6, 'E-006', 'Jorge', 'Castillo Vega', 'Controlador de tráfico', 'Tráfico y control', '2017-11-06', 26500.00, 'activo'),
        (7, 'E-007', 'Daniela', 'Ortiz Luna', 'Agente de atención al usuario', 'Atención al usuario', '2023-05-15', 15500.00, 'activo'),
        (8, 'E-008', 'Roberto', 'Salinas Mora', 'Oficial de seguridad', 'Seguridad y jurídico', '2021-08-23', 19800.00, 'activo'),
        (9, 'E-009', 'Patricia', 'Navarro Díaz', 'Supervisora de vías', 'Mantenimiento de infraestructura', '2016-04-18', 29000.00, 'activo'),
        (10, 'E-010', 'Luis', 'Fernández Ibarra', 'Abogado', 'Seguridad y jurídico', '2019-10-07', 34000.00, 'activo'),
    ]
    for fila in datos_empleados:
        EMPLEADOS.append(Empleado(*fila))

    # Unidades
    for u in _load_json('unidades.json'):
        operador = None
        oid = u.get('operador_id')
        if oid not in (None, '', 0):
            operador = _empleado_por_id(oid)
        UNIDADES.append(Unidad(
            numero_economico=u['numero_economico'],
            tipo=u['tipo'],
            linea=u.get('linea', ''),
            modelo=u.get('modelo', ''),
            estatus=u.get('estatus', 'disponible'),
            operador=operador,
            kilometraje=u.get('kilometraje', 0),
        ))

    # Materiales
    for m in _load_json('materiales.json'):
        MATERIALES.append(Material(
            clave=m['clave'],
            nombre=m['nombre'],
            unidad=m.get('unidad', 'pza'),
            existencia=m.get('existencia', 0),
            minimo=m.get('minimo', 0),
            costo_unitario=m.get('costo_unitario', 0),
        ))

    # Órdenes + materiales de orden
    lineas_por_folio = {}
    for linea in _load_json('lineas.json'):
        lineas_por_folio.setdefault(linea['folio'], []).append(linea)

    for o in _load_json('ordenes.json'):
        unidad = next((u for u in UNIDADES if u.numero_economico == o.get('unidad_id')), None)
        responsable = _empleado_por_id(o.get('responsable_id')) if o.get('responsable_id') else None
        orden = Orden(
            folio=o['folio'],
            unidad=unidad,
            origen=o.get('origen', ''),
            origen_asunto=o.get('origen_asunto', ''),
            linea=o.get('linea', ''),
            estacion=o.get('estacion', ''),
            falla=o.get('falla', ''),
            medio=o.get('medio', ''),
            importancia=o.get('importancia', ''),
            tipo=o.get('tipo', ''),
            estatus=o.get('estatus', 'recibido'),
            responsable=responsable,
            presupuesto=o.get('presupuesto', 0),
            mano_obra=o.get('mano_obra', 0),
            fecha_reporte=_parse_dt(o.get('fecha_reporte')),
            fecha_compromiso=_parse_date(o.get('fecha_compromiso')),
            fecha_entrega=_parse_date(o.get('fecha_entrega')),
            notas=o.get('notas', ''),
            usuario=o.get('usuario', ''),
        )
        for linea in lineas_por_folio.get(o['folio'], []):
            material = next((m for m in MATERIALES if m.clave == linea['clave']), None)
            om = OrdenMaterial(
                orden=orden,
                clave=material,
                cantidad=linea['cantidad'],
                costo_unitario=linea['costo_unitario'],
                total=linea['total'],
                fecha=_parse_dt(linea.get('fecha')),
                id=linea.get('id'),
            )
            orden.materiales.append(om)
        ORDENES.append(orden)

    # Movimientos
    for mv in _load_json('movimientos.json'):
        material = next((m for m in MATERIALES if m.clave == mv['clave']), None)
        MOVIMIENTOS.append(Movimiento(
            tipo=mv['tipo'],
            clave=material,
            cantidad=mv['cantidad'],
            costo_unitario=mv['costo_unitario'],
            folio=mv.get('folio', ''),
            usuario=mv.get('usuario', ''),
            fecha=_parse_dt(mv.get('fecha')),
            id=mv.get('id'),
        ))

    # Ajustar existencias según movimientos de salida ya registrados (evitar doble descuento:
    # los materiales.json ya reflejan existencia actual; movimientos son historial).
    # No se modifica existencia aquí.


cargar_seed()


# ---------------------------------------------------------------------------
# Helpers de consulta (reemplazan el ORM)
# ---------------------------------------------------------------------------

def todos_empleados():
    return [e for e in EMPLEADOS if e.estatus == 'activo']


def empleado_por_id(valor):
    if valor is None:
        return None
    texto = str(valor).strip()
    if not texto.isdigit():
        return None
    buscado = int(texto)
    for empleado in EMPLEADOS:
        if empleado.id == buscado:
            return empleado
    return None


def todas_unidades():
    return list(UNIDADES)


def unidad_por_numero(numero):
    for unidad in UNIDADES:
        if unidad.numero_economico == numero:
            return unidad
    return None


def existe_unidad(numero):
    return any(u.numero_economico == numero for u in UNIDADES)


def todos_materiales():
    return list(MATERIALES)


def material_por_clave(clave):
    for material in MATERIALES:
        if material.clave == clave:
            return material
    return None


def existe_material(clave):
    return any(m.clave == clave for m in MATERIALES)


def todas_ordenes():
    return list(ORDENES)


def orden_por_folio(folio):
    for orden in ORDENES:
        if orden.folio == folio:
            return orden
    return None


def ordenes_filtradas(estatus=None, importancia=None):
    resultado = list(ORDENES)
    if estatus:
        resultado = [o for o in resultado if o.estatus == estatus]
    if importancia:
        resultado = [o for o in resultado if o.importancia == importancia]
    resultado.sort(key=lambda o: o.fecha_reporte or datetime.min, reverse=True)
    return resultado


def nuevo_folio():
    prefijo = 'FL-{}-'.format(datetime.now().year)
    existentes = [o.folio for o in ORDENES if o.folio.startswith(prefijo)]
    if existentes:
        try:
            numero = max(int(f.split('-')[-1]) for f in existentes) + 1
        except ValueError:
            numero = len(existentes) + 1
    else:
        numero = 1
    return '{}{:04d}'.format(prefijo, numero)


def agregar_unidad(unidad):
    UNIDADES.append(unidad)


def agregar_material(material):
    MATERIALES.append(material)


def agregar_orden(orden):
    ORDENES.append(orden)


def agregar_movimiento(movimiento):
    MOVIMIENTOS.append(movimiento)


def todos_movimientos():
    return sorted(MOVIMIENTOS, key=lambda m: m.fecha or datetime.min, reverse=True)

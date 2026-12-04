"""Catálogos y reglas compartidas de Mantenimiento de flota (en memoria)."""
from datetime import date, datetime
from django.utils import timezone

from .models import (
    UNIDADES, MATERIALES, ORDENES, MOVIMIENTOS,
    nuevo_folio as _nuevo_folio_modelo,
    Empleado, Unidad, Material, Orden, OrdenMaterial, Movimiento, Bitacora,
    todos_empleados, empleado_por_id, todas_unidades, unidad_por_numero,
    existe_unidad, todos_materiales, material_por_clave, existe_material,
    todas_ordenes, orden_por_folio, ordenes_filtradas, nuevo_folio,
    agregar_unidad, agregar_material, agregar_orden, agregar_movimiento,
    todos_movimientos,
)

MEDIOS = [
    ('radio', 'Radio'),
    ('telefono', 'Teléfono'),
    ('correo', 'Correo'),
    ('oficio', 'Oficio'),
    ('presencial', 'Presencial'),
    ('whatsapp', 'WhatsApp'),
]

IMPORTANCIAS = [
    ('critica', 'Crítica'),
    ('alta', 'Alta'),
    ('media', 'Media'),
    ('baja', 'Baja'),
]

TIPOS = [
    ('preventivo', 'Preventivo'),
    ('correctivo', 'Correctivo'),
    ('inspeccion', 'Inspección'),
]

ESTATUS = [
    ('recibido', 'Recibido'),
    ('programado', 'Programado'),
    ('en_proceso', 'En proceso'),
    ('terminado', 'Terminado'),
    ('entregado', 'Entregado'),
    ('cancelado', 'Cancelado'),
]

TIPOS_UNIDAD = [
    ('tren', 'Tren'),
    ('autobus', 'Autobús'),
    ('cabina', 'Cabina'),
    ('bici', 'Bicicleta'),
]

ESTATUS_UNIDAD = [
    ('disponible', 'Disponible'),
    ('en_taller', 'En taller'),
    ('fuera_servicio', 'Fuera de servicio'),
]

CERRADOS = ('entregado', 'cancelado')


def nuevo_folio():
    return _nuevo_folio_modelo()


def hoy():
    return timezone.localdate().isoformat()


def etiqueta(catalogo, clave, por_defecto='—'):
    for valor, nombre in catalogo:
        if valor == clave:
            return nombre
    return por_defecto


def costo_materiales(orden):
    total = sum((linea.total for linea in orden.materiales), 0)
    return round(float(total or 0), 2)


def costo_total(orden):
    return round(costo_materiales(orden) + float(orden.mano_obra or 0), 2)


def desviacion(orden):
    presupuesto = float(orden.presupuesto or 0)
    if not presupuesto:
        return None
    return round(costo_total(orden) - presupuesto, 2)


def vencida(orden):
    if not orden.fecha_compromiso or orden.estatus in ('terminado', 'entregado', 'cancelado'):
        return False
    return orden.fecha_compromiso < timezone.localdate()


def faltantes():
    filas = []
    for material in MATERIALES:
        if material.existencia < material.minimo:
            falta = material.minimo - material.existencia
            filas.append({
                'clave': material.clave,
                'nombre': material.nombre,
                'unidad': material.unidad,
                'existencia': material.existencia,
                'minimo': material.minimo,
                'faltante': falta,
                'reposicion': round(falta * float(material.costo_unitario), 2),
            })
    filas.sort(key=lambda fila: (-fila['faltante'], fila['nombre']))
    return filas


def consumido():
    acumulado = {}
    for movimiento in MOVIMIENTOS:
        if movimiento.tipo != 'salida':
            continue
        material = movimiento.clave
        clave = material.clave if material else ''
        fila = acumulado.setdefault(clave, {
            'clave': clave,
            'nombre': material.nombre if material else '',
            'unidad': material.unidad if material else '',
            'cantidad': 0,
            'costo': 0.0,
        })
        fila['cantidad'] += movimiento.cantidad
        fila['costo'] = round(fila['costo'] + float(movimiento.costo_unitario) * movimiento.cantidad, 2)
    return sorted(acumulado.values(), key=lambda fila: -fila['costo'])


def mover(material, tipo, cantidad, folio='', usuario=''):
    if cantidad <= 0:
        return 'La cantidad debe ser mayor que cero.'
    if tipo == 'salida' and cantidad > material.existencia:
        return ('Sólo hay {} {} de {}. Registra una entrada antes de consumirlo.'
                .format(material.existencia, material.unidad, material.nombre))
    material.existencia += cantidad if tipo == 'entrada' else -cantidad
    movimiento = Movimiento(
        tipo=tipo,
        clave=material,
        cantidad=cantidad,
        costo_unitario=material.costo_unitario,
        folio=folio or '',
        usuario=usuario or '',
        fecha=timezone.now(),
    )
    agregar_movimiento(movimiento)
    return None


def anotar(orden, usuario, estatus, nota):
    bitacora = Bitacora(
        orden=orden,
        fecha=timezone.now(),
        usuario=(usuario or '')[:150],
        estatus=estatus or orden.estatus,
        nota=(nota or '')[:400],
    )
    orden.bitacora.append(bitacora)
    return bitacora

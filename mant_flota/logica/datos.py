"""Catálogos y reglas compartidas de Mantenimiento de flota.

Los datos del departamento viven en archivos JSON dentro de logica/banco/
(ver almacen.py), porque no se pueden agregar tablas a la base compartida.
Aquí sólo van los catálogos, los cálculos de costo y los movimientos de
inventario.
"""
from django.utils import timezone

from . import almacen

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


def hoy():
    return timezone.localdate().isoformat()


def etiqueta(catalogo, clave, por_defecto='—'):
    """Nombre legible de una opción del catálogo."""
    for valor, nombre in catalogo:
        if valor == clave:
            return nombre
    return por_defecto


def nuevo_folio():
    """Siguiente folio del año: FL-2026-0003."""
    prefijo = f'FL-{timezone.localdate().year}-'
    numeros = [int(orden.folio.split('-')[-1]) for orden in almacen.ordenes()
               if orden.folio.startswith(prefijo) and orden.folio.split('-')[-1].isdigit()]
    return f'{prefijo}{max(numeros, default=0) + 1:04d}'


def costo_materiales(orden):
    return round(sum(float(linea.total) for linea in almacen.lineas(orden.folio)), 2)


def costo_total(orden):
    return round(costo_materiales(orden) + float(orden.mano_obra or 0), 2)


def desviacion(orden):
    """Diferencia contra el presupuesto, o None si no se capturó presupuesto."""
    presupuesto = float(orden.presupuesto or 0)
    if not presupuesto:
        return None
    return round(costo_total(orden) - presupuesto, 2)


def vencida(orden):
    if not orden.fecha_compromiso or orden.estatus in ('terminado', 'entregado', 'cancelado'):
        return False
    return orden.fecha_compromiso < timezone.localdate()


def faltantes():
    """Materiales por debajo del mínimo, con lo que cuesta reponerlos."""
    filas = []
    for material in almacen.materiales():
        if material.existencia >= material.minimo:
            continue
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
    """Total de material que salió del inventario, por clave."""
    acumulado = {}
    for movimiento in reversed(almacen.movimientos()):
        if movimiento.tipo != 'salida':
            continue
        material = almacen.material(movimiento.clave)
        fila = acumulado.setdefault(movimiento.clave, {
            'clave': movimiento.clave,
            'nombre': material.nombre if material else movimiento.clave,
            'unidad': material.unidad if material else '',
            'cantidad': 0,
            'costo': 0.0,
        })
        fila['cantidad'] += movimiento.cantidad
        fila['costo'] = round(fila['costo'] + float(movimiento.costo_unitario) * movimiento.cantidad, 2)
    return sorted(acumulado.values(), key=lambda fila: -fila['costo'])


def mover(material, tipo, cantidad, folio='', usuario=''):
    """Registra una entrada o salida de inventario. Devuelve None si salió bien."""
    if cantidad <= 0:
        return 'La cantidad debe ser mayor que cero.'
    if tipo == 'salida' and cantidad > material.existencia:
        return ('Sólo hay {} {} de {}. Registra una entrada antes de consumirlo.'
                .format(material.existencia, material.unidad, material.nombre))
    material.existencia += cantidad if tipo == 'entrada' else -cantidad
    almacen.guardar_material(material)
    almacen.nuevo_movimiento(
        tipo=tipo,
        material_obj=material,
        cantidad=cantidad,
        costo_unitario=material.costo_unitario,
        folio=folio,
        usuario=usuario,
        fecha=timezone.now(),
    )
    return None


def anotar(orden, usuario, estatus, nota):
    """Agrega un paso a la bitácora de la orden."""
    almacen.nuevo_paso(
        folio=orden.folio,
        fecha=timezone.now(),
        usuario=(usuario or '')[:150],
        estatus=estatus or orden.estatus,
        nota=(nota or '')[:400],
    )

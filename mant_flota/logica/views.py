"""LÓGICA de Mantenimiento de flota.

Ingeniería sólo manda el reporte: aquí se abre la orden de trabajo y se deciden
el medio, la importancia, el tipo, la unidad, el responsable y las fechas.
También se administran las unidades, el inventario de material, los costos y los
reportes de consumido, faltante y entrega de unidad. La pantalla (HTML) va en
../vista/.
"""
from datetime import date
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from core.decorators import rol_requerido
from core.departamentos import DEPARTAMENTOS
from core.notificaciones import enviar, leer, marcar_leida
from recursos_humanos.logica.models import Empleado

from . import datos
from .models import Material, Movimiento, Orden, OrdenMaterial, Unidad

ROL = 'flota'


# --- Ayudas -----------------------------------------------------------------

def _ctx(seccion, **extra):
    contexto = {
        'depto': DEPARTAMENTOS[ROL],
        'seccion': seccion,
        'medios': datos.MEDIOS,
        'importancias': datos.IMPORTANCIAS,
        'tipos': datos.TIPOS,
        'estatus_catalogo': datos.ESTATUS,
        'tipos_unidad': datos.TIPOS_UNIDAD,
        'estatus_unidad': datos.ESTATUS_UNIDAD,
        'hoy': datos.hoy(),
    }
    contexto.update(extra)
    return contexto


def _texto(valor, limite=300):
    return ' '.join(str(valor or '').split())[:limite]


def _opcion(valor, catalogo):
    valor = (valor or '').strip()
    return valor if any(valor == clave for clave, _ in catalogo) else ''


def _decimal(valor):
    texto = str(valor or '').strip().replace(' ', '')
    if not texto:
        return Decimal('0.00')
    if ',' in texto and '.' in texto:
        texto = texto.replace(',', '')
    else:
        texto = texto.replace(',', '.')
    try:
        return max(Decimal(texto), Decimal('0')).quantize(Decimal('0.01'))
    except (InvalidOperation, ValueError):
        return Decimal('0.00')


def _entero(valor):
    return int(_decimal(valor))


def _fecha(valor):
    if not valor:
        return None
    try:
        return date.fromisoformat(str(valor))
    except ValueError:
        return None


def _dinero(valor):
    """Importe con signo delante: -$1200.00 en vez de $-1200.00."""
    if valor is None:
        return '—'
    signo = '+' if valor > 0 else ('-' if valor < 0 else '')
    return f'{signo}${abs(valor):.2f}'


def _usuario(request):
    return request.user.get_full_name() or request.user.username


def _empleados():
    return Empleado.objects.filter(estatus='activo').order_by('nombre', 'apellidos')


def _empleado_de(valor):
    valor = _texto(valor, 10)
    return Empleado.objects.filter(pk=valor).first() if valor.isdigit() else None


def _unidad_de(request, informacion=None):
    """La unidad que se eligió en el formulario, o None si no existe."""
    informacion = informacion or {}
    numero = _texto(request.POST.get('unidad') or informacion.get('unidad'), 20)
    if not numero:
        messages.error(request, 'Elige la unidad a la que corresponde el reporte.')
        return None
    unidad = Unidad.objects.filter(pk=numero).first()
    if unidad is None:
        messages.error(request, f'La unidad {numero} no está registrada. Dala de alta en Unidades.')
    return unidad


def _resumen_reporte(mensaje):
    """Arma el texto de la falla con lo que haya mandado Ingeniería."""
    informacion = (mensaje or {}).get('datos') or {}
    partes = []
    for clave in ('motivo', 'descripcion', 'falla', 'observaciones'):
        valor = informacion.get(clave)
        if valor:
            partes.append(str(valor))
    return _texto(' · '.join(partes), 400)


def _bitacora(orden):
    return [{
        'cuando': paso.fecha,
        'usuario': paso.usuario or '—',
        'estatus': datos.etiqueta(datos.ESTATUS, paso.estatus),
        'nota': paso.nota,
    } for paso in orden.bitacora.order_by('-fecha')]


def _materiales(orden):
    return [{
        'id': linea.pk,
        'clave': linea.clave_id,
        'nombre': linea.clave.nombre,
        'unidad': linea.clave.unidad,
        'cantidad': linea.cantidad,
        'costo_unitario': linea.costo_unitario,
        'total': linea.total,
    } for linea in orden.materiales.select_related('clave')]


# --- Reportes recibidos de Ingeniería ---------------------------------------

@rol_requerido(ROL)
def panel(request):
    if request.method == 'POST':
        accion = request.POST.get('accion')
        if accion == 'abrir':
            return _abrir_orden(request)
        if accion == 'nueva':
            # Aviso que llegó por radio, teléfono o en persona, sin pasar por el buzón.
            return _crear_orden(request)

    por_origen = dict(Orden.objects.exclude(origen='').values_list('origen', 'folio'))
    recibidos = []
    for mensaje in leer(ROL):
        mensaje['de_nombre'] = DEPARTAMENTOS.get(mensaje.get('de'), {}).get('nombre', mensaje.get('de'))
        mensaje['folio'] = por_origen.get(mensaje['id'], '')
        recibidos.append(mensaje)

    abiertas = Orden.objects.exclude(estatus__in=datos.CERRADOS)
    extra = {
        'recibidos': recibidos,
        'pendientes': [m for m in recibidos if not m['folio']],
        'unidades': [{
            'numero_economico': unidad.numero_economico,
            'tipo_nombre': datos.etiqueta(datos.TIPOS_UNIDAD, unidad.tipo),
        } for unidad in Unidad.objects.all()],
        'kpi_abiertas': abiertas.count(),
        'kpi_taller': Orden.objects.filter(estatus='en_proceso').count(),
        'kpi_vencidas': sum(1 for orden in abiertas if datos.vencida(orden)),
        'kpi_faltantes': len(datos.faltantes()),
    }
    return render(request, 'mant_flota/vista/panel.html', _ctx('panel', **extra))


def _abrir_orden(request):
    notif_id = _texto(request.POST.get('notif'), 40)
    origen = next((m for m in leer(ROL) if m['id'] == notif_id), None)
    if origen is None:
        messages.error(request, 'Ese reporte ya no está en el buzón.')
        return redirect('mant_flota:panel')
    return _crear_orden(request, origen)


def _crear_orden(request, origen=None):
    """Da de alta la orden con la clasificación que decide flota."""
    origen = origen or {}
    informacion = origen.get('datos') or {}
    unidad = _unidad_de(request, informacion)
    if unidad is None:
        return redirect('mant_flota:panel')

    usuario = _usuario(request)
    folio = datos.nuevo_folio()
    with transaction.atomic():
        orden = Orden.objects.create(
            folio=folio,
            unidad=unidad,
            origen=origen.get('id', ''),
            origen_asunto=_texto(origen.get('asunto'), 120),
            linea=_texto(request.POST.get('linea') or informacion.get('linea'), 20) or unidad.linea,
            estacion=_texto(request.POST.get('estacion') or informacion.get('estacion'), 60),
            falla=_texto(request.POST.get('falla') or _resumen_reporte(origen), 400),
            medio=_opcion(request.POST.get('medio'), datos.MEDIOS),
            importancia=_opcion(request.POST.get('importancia'), datos.IMPORTANCIAS),
            tipo=_opcion(request.POST.get('tipo'), datos.TIPOS),
            estatus='recibido',
            responsable=_empleado_de(request.POST.get('responsable')),
            presupuesto=_decimal(request.POST.get('presupuesto')),
            fecha_reporte=timezone.now(),
            fecha_compromiso=_fecha(request.POST.get('fecha_compromiso')),
            usuario=usuario,
        )
        datos.anotar(
            orden, usuario, 'recibido',
            'Reporte recibido de Ingeniería y abierto como orden de trabajo.'
            if orden.origen else 'Orden de trabajo creada en Mantenimiento de flota.',
        )

    if origen.get('archivo'):
        marcar_leida(ROL, origen['archivo'])
    messages.success(request, f'Orden {folio} abierta para la unidad {unidad.numero_economico}.')
    return redirect('mant_flota:orden', folio=folio)


# --- Órdenes de trabajo -----------------------------------------------------

@rol_requerido(ROL)
def ordenes(request):
    filtro_estatus = _opcion(request.GET.get('estatus'), datos.ESTATUS)
    filtro_importancia = _opcion(request.GET.get('importancia'), datos.IMPORTANCIAS)

    consulta = Orden.objects.select_related('unidad').order_by('-fecha_reporte')
    if filtro_estatus:
        consulta = consulta.filter(estatus=filtro_estatus)
    if filtro_importancia:
        consulta = consulta.filter(importancia=filtro_importancia)

    filas = [{
        'folio': orden.folio,
        'unidad': orden.unidad_id,
        'linea': orden.linea,
        'tipo_nombre': datos.etiqueta(datos.TIPOS, orden.tipo),
        'importancia': orden.importancia,
        'importancia_nombre': datos.etiqueta(datos.IMPORTANCIAS, orden.importancia),
        'medio_nombre': datos.etiqueta(datos.MEDIOS, orden.medio),
        'estatus': orden.estatus,
        'estatus_nombre': datos.etiqueta(datos.ESTATUS, orden.estatus),
        'compromiso': orden.fecha_compromiso,
        'vencida': datos.vencida(orden),
        'costo': datos.costo_total(orden),
    } for orden in consulta]

    return render(request, 'mant_flota/vista/ordenes.html', _ctx(
        'ordenes',
        filas=filas,
        filtro_estatus=filtro_estatus,
        filtro_importancia=filtro_importancia,
        total_costo=round(sum(fila['costo'] for fila in filas), 2),
    ))


@rol_requerido(ROL)
def orden(request, folio):
    actual = get_object_or_404(Orden.objects.select_related('unidad'), folio=folio)

    if request.method == 'POST':
        accion = request.POST.get('accion')
        if accion in ('clasificar', 'estatus', 'material', 'devolver', 'mano_obra'):
            _atender_orden(request, actual)
        return redirect('mant_flota:orden', folio=folio)

    return render(request, 'mant_flota/vista/orden.html', _ctx(
        'orden',
        orden=actual,
        materiales_orden=_materiales(actual),
        inventario=Material.objects.all(),
        empleados=_empleados(),
        historial=_bitacora(actual),
        unidades=Unidad.objects.all(),
        costo_materiales=datos.costo_materiales(actual),
        costo_total=datos.costo_total(actual),
        desviacion=datos.desviacion(actual),
        desviacion_texto=_dinero(datos.desviacion(actual)),
        vencida=datos.vencida(actual),
        medio_nombre=datos.etiqueta(datos.MEDIOS, actual.medio),
        importancia_nombre=datos.etiqueta(datos.IMPORTANCIAS, actual.importancia),
        tipo_nombre=datos.etiqueta(datos.TIPOS, actual.tipo),
        estatus_nombre=datos.etiqueta(datos.ESTATUS, actual.estatus),
    ))


def _atender_orden(request, actual):
    """Aplica la acción enviada desde la pantalla de la orden."""
    usuario = _usuario(request)
    accion = request.POST.get('accion')

    if accion == 'clasificar':
        unidad = Unidad.objects.filter(pk=request.POST.get('unidad', '')).first()
        actual.unidad = unidad or actual.unidad
        actual.linea = _texto(request.POST.get('linea'), 20)
        actual.estacion = _texto(request.POST.get('estacion'), 60)
        actual.falla = _texto(request.POST.get('falla'), 400)
        actual.notas = _texto(request.POST.get('notas'), 800)
        actual.medio = _opcion(request.POST.get('medio'), datos.MEDIOS)
        actual.importancia = _opcion(request.POST.get('importancia'), datos.IMPORTANCIAS)
        actual.tipo = _opcion(request.POST.get('tipo'), datos.TIPOS)
        actual.responsable = _empleado_de(request.POST.get('responsable'))
        actual.fecha_compromiso = _fecha(request.POST.get('fecha_compromiso'))
        actual.presupuesto = _decimal(request.POST.get('presupuesto'))
        actual.save()
        datos.anotar(actual, usuario, actual.estatus, 'Se actualizó la clasificación de la orden.')
        messages.success(request, 'Datos de la orden guardados.')
        return

    if accion == 'estatus':
        nuevo = _opcion(request.POST.get('estatus'), datos.ESTATUS)
        nota = _texto(request.POST.get('nota'), 300)
        if not nuevo:
            messages.error(request, 'Elige un estatus válido.')
        elif nuevo == actual.estatus:
            messages.info(request, 'La orden ya estaba en ese estatus.')
        else:
            actual.estatus = nuevo
            if nuevo == 'entregado':
                actual.fecha_entrega = timezone.localdate()
            actual.save()
            datos.anotar(
                actual, usuario, nuevo,
                nota or f'Estatus cambiado a {datos.etiqueta(datos.ESTATUS, nuevo)}.',
            )
            messages.success(request, f'La orden quedó en {datos.etiqueta(datos.ESTATUS, nuevo)}.')
        return

    if accion == 'material':
        material = Material.objects.filter(pk=request.POST.get('clave', '')).first()
        if material is None:
            messages.error(request, 'Elige un material del inventario.')
            return
        cantidad = _entero(request.POST.get('cantidad'))
        with transaction.atomic():
            error = datos.mover(material, 'salida', cantidad, actual.folio, usuario)
            if error:
                messages.error(request, error)
                return
            OrdenMaterial.objects.create(
                orden=actual,
                clave=material,
                cantidad=cantidad,
                costo_unitario=material.costo_unitario,
                total=material.costo_unitario * cantidad,
                fecha=timezone.now(),
            )
            datos.anotar(
                actual, usuario, actual.estatus,
                'Se cargó material: {} {} de {}.'.format(cantidad, material.unidad, material.nombre),
            )
        messages.success(request, 'Material cargado a la orden y descontado del inventario.')
        return

    if accion == 'devolver':
        indice = _texto(request.POST.get('indice'), 20)
        linea = actual.materiales.filter(pk=indice).first() if indice.isdigit() else None
        if linea is None:
            messages.error(request, 'No se encontró ese material en la orden.')
            return
        with transaction.atomic():
            datos.mover(linea.clave, 'entrada', linea.cantidad, actual.folio, usuario)
            datos.anotar(
                actual, usuario, actual.estatus,
                'Se devolvió al inventario: {} de {}.'.format(linea.cantidad, linea.clave.nombre),
            )
            linea.delete()
        messages.success(request, 'Material devuelto al inventario.')
        return

    if accion == 'mano_obra':
        monto = _decimal(request.POST.get('mano_obra'))
        actual.mano_obra = monto
        actual.save()
        datos.anotar(actual, usuario, actual.estatus, f'Mano de obra registrada: ${monto:,.2f}.')
        messages.success(request, 'Mano de obra actualizada.')


# --- Unidades ---------------------------------------------------------------

@rol_requerido(ROL)
def unidades(request):
    if request.method == 'POST':
        accion = request.POST.get('accion')
        if accion == 'alta':
            numero = _texto(request.POST.get('numero_economico'), 20).upper()
            tipo = _opcion(request.POST.get('tipo'), datos.TIPOS_UNIDAD)
            if not numero or not tipo:
                messages.error(request, 'Escribe el número económico y elige el tipo de unidad.')
            elif Unidad.objects.filter(pk=numero).exists():
                messages.error(request, f'La unidad {numero} ya está registrada.')
            else:
                Unidad.objects.create(
                    numero_economico=numero,
                    tipo=tipo,
                    linea=_texto(request.POST.get('linea'), 20),
                    modelo=_texto(request.POST.get('modelo'), 60),
                    estatus='disponible',
                    operador=_empleado_de(request.POST.get('operador')),
                    kilometraje=_entero(request.POST.get('kilometraje')),
                )
                messages.success(request, f'Unidad {numero} agregada a la flota.')
        elif accion == 'actualizar':
            unidad = Unidad.objects.filter(pk=request.POST.get('numero_economico', '')).first()
            if unidad is None:
                messages.error(request, 'No encontré esa unidad.')
            else:
                unidad.linea = _texto(request.POST.get('linea'), 20)
                unidad.modelo = _texto(request.POST.get('modelo'), 60)
                unidad.estatus = _opcion(request.POST.get('estatus'), datos.ESTATUS_UNIDAD) or unidad.estatus
                unidad.operador = _empleado_de(request.POST.get('operador'))
                unidad.kilometraje = _entero(request.POST.get('kilometraje'))
                unidad.save()
                messages.success(request, f'Unidad {unidad.numero_economico} actualizada.')
        return redirect('mant_flota:unidades')

    abiertas = {}
    for fila in Orden.objects.exclude(estatus__in=datos.CERRADOS).values('unidad_id'):
        abiertas[fila['unidad_id']] = abiertas.get(fila['unidad_id'], 0) + 1

    filas = [{
        'numero_economico': unidad.numero_economico,
        'tipo': unidad.tipo,
        'tipo_nombre': datos.etiqueta(datos.TIPOS_UNIDAD, unidad.tipo),
        'linea': unidad.linea,
        'modelo': unidad.modelo,
        'estatus': unidad.estatus,
        'estatus_nombre': datos.etiqueta(datos.ESTATUS_UNIDAD, unidad.estatus),
        'operador': unidad.operador,
        'kilometraje': unidad.kilometraje,
        'abiertas': abiertas.get(unidad.numero_economico, 0),
    } for unidad in Unidad.objects.select_related('operador')]

    return render(request, 'mant_flota/vista/unidades.html', _ctx(
        'unidades', filas=filas, empleados=_empleados(),
    ))


# --- Inventario de material -------------------------------------------------

@rol_requerido(ROL)
def inventario(request):
    if request.method == 'POST':
        accion = request.POST.get('accion')
        usuario = _usuario(request)
        if accion == 'alta':
            clave = _texto(request.POST.get('clave'), 20).upper()
            nombre = _texto(request.POST.get('nombre'), 80)
            if not clave or not nombre:
                messages.error(request, 'La clave y el nombre del material son obligatorios.')
            elif Material.objects.filter(pk=clave).exists():
                messages.error(request, f'La clave {clave} ya existe; registra una entrada para sumar existencia.')
            else:
                Material.objects.create(
                    clave=clave,
                    nombre=nombre,
                    unidad=_texto(request.POST.get('unidad'), 12) or 'pza',
                    existencia=_entero(request.POST.get('existencia')),
                    minimo=_entero(request.POST.get('minimo')),
                    costo_unitario=_decimal(request.POST.get('costo')),
                )
                messages.success(request, f'Material {clave} agregado al inventario.')
        elif accion == 'entrada':
            material = Material.objects.filter(pk=request.POST.get('clave', '')).first()
            if material is None:
                messages.error(request, 'Elige un material del inventario.')
            else:
                error = datos.mover(
                    material, 'entrada', _entero(request.POST.get('cantidad')), '', usuario,
                )
                if error:
                    messages.error(request, error)
                else:
                    messages.success(request, 'Entrada de material registrada.')
        return redirect('mant_flota:inventario')

    filas = [{
        'clave': material.clave,
        'nombre': material.nombre,
        'unidad': material.unidad,
        'existencia': material.existencia,
        'minimo': material.minimo,
        'faltante': max(material.minimo - material.existencia, 0),
        'costo': float(material.costo_unitario),
        'valor': round(material.existencia * float(material.costo_unitario), 2),
    } for material in Material.objects.all()]

    movimientos = [{
        'cuando': movimiento.fecha,
        'tipo': 'Entrada' if movimiento.tipo == 'entrada' else 'Salida',
        'nombre': movimiento.clave.nombre,
        'cantidad': movimiento.cantidad,
        'unidad': movimiento.clave.unidad,
        'folio': movimiento.folio or '—',
        'usuario': movimiento.usuario or '—',
    } for movimiento in Movimiento.objects.select_related('clave')[:30]]

    return render(request, 'mant_flota/vista/inventario.html', _ctx(
        'inventario',
        filas=filas,
        materiales=filas,
        movimientos=movimientos,
        valor_total=round(sum(fila['valor'] for fila in filas), 2),
        bajo_minimo=sum(1 for fila in filas if fila['faltante']),
    ))


# --- Costos y presupuesto ---------------------------------------------------

@rol_requerido(ROL)
def costos(request):
    filas = []
    for orden in Orden.objects.select_related('unidad'):
        refacciones = datos.costo_materiales(orden)
        mano_obra = float(orden.mano_obra or 0)
        filas.append({
            'folio': orden.folio,
            'unidad': orden.unidad_id,
            'estatus': orden.estatus,
            'estatus_nombre': datos.etiqueta(datos.ESTATUS, orden.estatus),
            'refacciones': refacciones,
            'mano_obra': mano_obra,
            'total': round(refacciones + mano_obra, 2),
            'presupuesto': float(orden.presupuesto or 0),
            'desviacion': datos.desviacion(orden),
            'diferencia': _dinero(datos.desviacion(orden)),
        })
    filas.sort(key=lambda fila: fila['folio'], reverse=True)

    totales = {
        'refacciones': round(sum(fila['refacciones'] for fila in filas), 2),
        'mano_obra': round(sum(fila['mano_obra'] for fila in filas), 2),
        'total': round(sum(fila['total'] for fila in filas), 2),
        'presupuesto': round(sum(fila['presupuesto'] for fila in filas), 2),
    }
    return render(request, 'mant_flota/vista/costos.html', _ctx(
        'costos',
        filas=filas,
        totales=totales,
        sin_presupuesto=sum(1 for fila in filas if not fila['presupuesto']),
    ))


# --- Reportes de consumido, faltante y entrega ------------------------------

# Ingeniería y proyectos es el único destino del envío de reportes.
DESTINO_REPORTES = 'ingenieria'

# Reportes que genera el departamento y que se pueden enviar.
ENVIABLES = (
    ('consumido', 'Material consumido'),
    ('faltante', 'Material faltante'),
    ('entrega', 'Entrega de unidad'),
)


def _entregas():
    filas = [{
        'folio': orden.folio,
        'unidad': orden.unidad_id,
        'estatus_nombre': datos.etiqueta(datos.ESTATUS, orden.estatus),
        'tipo_nombre': datos.etiqueta(datos.TIPOS, orden.tipo),
        'entrega': orden.fecha_entrega,
        'costo': datos.costo_total(orden),
        'materiales': orden.materiales.count(),
        'orden_de': orden.fecha_reporte,
    } for orden in Orden.objects.filter(estatus__in=('terminado', 'entregado')).select_related('unidad')]
    filas.sort(key=lambda fila: fila['orden_de'], reverse=True)
    return filas


def _enviar_reportes(request, consumido, faltantes, entregas):
    """Manda a Ingeniería y proyectos los reportes que se marcaron en la pantalla."""
    elegidos = [clave for clave in request.POST.getlist('reporte') if clave in dict(ENVIABLES)]
    if not elegidos:
        messages.error(request, 'Elige al menos un reporte para enviar.')
        return

    resumen = {
        'consumido': {
            'Reporte': 'Material consumido',
            'Partidas': len(consumido),
            'Total consumido': f'${sum(fila["costo"] for fila in consumido):.2f}',
        },
        'faltante': {
            'Reporte': 'Material faltante',
            'Materiales bajo mínimo': len(faltantes),
            'Costo de reposición': f'${sum(fila["reposicion"] for fila in faltantes):.2f}',
        },
        'entrega': {
            'Reporte': 'Entrega de unidad',
            'Unidades entregadas': len(entregas),
        },
    }

    nombres = []
    for clave in elegidos:
        nombre = dict(ENVIABLES)[clave]
        enviar(ROL, DESTINO_REPORTES, nombre, resumen[clave])
        nombres.append(nombre)
    messages.success(
        request,
        'Se envió a {}: {}.'.format(DEPARTAMENTOS[DESTINO_REPORTES]['nombre'], ', '.join(nombres)),
    )


@rol_requerido(ROL)
def reportes(request):
    consumido = datos.consumido()
    faltantes = datos.faltantes()
    entregas = _entregas()

    if request.method == 'POST' and request.POST.get('accion') == 'enviar':
        _enviar_reportes(request, consumido, faltantes, entregas)
        return redirect('mant_flota:reportes')

    return render(request, 'mant_flota/vista/reportes.html', _ctx(
        'reportes',
        consumido=consumido,
        total_consumido=round(sum(fila['costo'] for fila in consumido), 2),
        faltantes=faltantes,
        total_reposicion=round(sum(fila['reposicion'] for fila in faltantes), 2),
        entregas=entregas,
        enviables=ENVIABLES,
        destino=DEPARTAMENTOS[DESTINO_REPORTES]['nombre'],
    ))


@rol_requerido(ROL)
def entrega(request, folio):
    actual = get_object_or_404(Orden.objects.select_related('unidad'), folio=folio)
    return render(request, 'mant_flota/vista/entrega.html', _ctx(
        'entrega',
        orden=actual,
        materiales=_materiales(actual),
        costo_materiales=datos.costo_materiales(actual),
        costo_total=datos.costo_total(actual),
        historial=_bitacora(actual),
        medio_nombre=datos.etiqueta(datos.MEDIOS, actual.medio),
        importancia_nombre=datos.etiqueta(datos.IMPORTANCIAS, actual.importancia),
        tipo_nombre=datos.etiqueta(datos.TIPOS, actual.tipo),
        estatus_nombre=datos.etiqueta(datos.ESTATUS, actual.estatus),
    ))

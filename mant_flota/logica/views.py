"""LÓGICA de Mantenimiento de flota.

Ingeniería sólo manda el reporte: aquí se abre la orden de trabajo y se deciden
el medio, la importancia, el tipo, la unidad, el responsable y las fechas.
También se administran las unidades, el inventario de material, los costos y los
reportes de consumido, faltante y entrega de unidad. La pantalla (HTML) va en
../vista/.

Los datos se guardan en archivos JSON dentro de logica/banco/ (ver almacen.py):
este departamento no agrega tablas a la base compartida.
"""
from datetime import date
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils import timezone

from core.decorators import rol_requerido
from core.departamentos import DEPARTAMENTOS
from core.notificaciones import enviar, leer, marcar_leida
from recursos_humanos.logica.models import Empleado

from . import almacen, datos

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
    elegida = almacen.unidad(numero)
    if elegida is None:
        messages.error(request, f'La unidad {numero} no está registrada. Dala de alta en Unidades.')
    return elegida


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
    } for paso in reversed(almacen.pasos(orden.folio))]


def _materiales(orden):
    filas = []
    for linea in almacen.lineas(orden.folio):
        material = almacen.material(linea.clave)
        filas.append({
            'id': linea.id,
            'clave': linea.clave,
            'nombre': material.nombre if material else linea.clave,
            'unidad': material.unidad if material else '',
            'cantidad': linea.cantidad,
            'costo_unitario': linea.costo_unitario,
            'total': linea.total,
        })
    return filas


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

    ordenes = almacen.ordenes()
    por_origen = {actual.origen: actual.folio for actual in ordenes if actual.origen}
    recibidos = []
    for mensaje in leer(ROL):
        mensaje['de_nombre'] = DEPARTAMENTOS.get(mensaje.get('de'), {}).get('nombre', mensaje.get('de'))
        mensaje['folio'] = por_origen.get(mensaje['id'], '')
        recibidos.append(mensaje)

    abiertas = [actual for actual in ordenes if actual.estatus not in datos.CERRADOS]
    extra = {
        'recibidos': recibidos,
        'pendientes': [m for m in recibidos if not m['folio']],
        'unidades': [{
            'numero_economico': unidad.numero_economico,
            'tipo_nombre': datos.etiqueta(datos.TIPOS_UNIDAD, unidad.tipo),
        } for unidad in almacen.unidades()],
        'kpi_abiertas': len(abiertas),
        'kpi_taller': sum(1 for actual in abiertas if actual.estatus == 'en_proceso'),
        'kpi_vencidas': sum(1 for actual in abiertas if datos.vencida(actual)),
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
    responsable = _empleado_de(request.POST.get('responsable'))
    compromiso = _fecha(request.POST.get('fecha_compromiso'))
    actual = almacen.Orden.de_dict({
        'folio': folio,
        'unidad_id': unidad.numero_economico,
        'origen': origen.get('id', ''),
        'origen_asunto': _texto(origen.get('asunto'), 120),
        'linea': _texto(request.POST.get('linea') or informacion.get('linea'), 20) or unidad.linea,
        'estacion': _texto(request.POST.get('estacion') or informacion.get('estacion'), 60),
        'falla': _texto(request.POST.get('falla') or _resumen_reporte(origen), 400),
        'medio': _opcion(request.POST.get('medio'), datos.MEDIOS),
        'importancia': _opcion(request.POST.get('importancia'), datos.IMPORTANCIAS),
        'tipo': _opcion(request.POST.get('tipo'), datos.TIPOS),
        'estatus': 'recibido',
        'responsable_id': responsable.pk if responsable else None,
        'presupuesto': float(_decimal(request.POST.get('presupuesto'))),
        'mano_obra': 0.0,
        'fecha_reporte': timezone.now().isoformat(),
        'fecha_compromiso': compromiso.isoformat() if compromiso else None,
        'fecha_entrega': None,
        'notas': '',
        'usuario': usuario,
    })
    almacen.guardar_orden(actual)
    datos.anotar(
        actual, usuario, 'recibido',
        'Reporte recibido de Ingeniería y abierto como orden de trabajo.'
        if actual.origen else 'Orden de trabajo creada en Mantenimiento de flota.',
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

    consulta = almacen.ordenes()
    if filtro_estatus:
        consulta = [actual for actual in consulta if actual.estatus == filtro_estatus]
    if filtro_importancia:
        consulta = [actual for actual in consulta if actual.importancia == filtro_importancia]

    filas = [{
        'folio': actual.folio,
        'unidad': actual.unidad_id,
        'linea': actual.linea,
        'tipo_nombre': datos.etiqueta(datos.TIPOS, actual.tipo),
        'importancia': actual.importancia,
        'importancia_nombre': datos.etiqueta(datos.IMPORTANCIAS, actual.importancia),
        'medio_nombre': datos.etiqueta(datos.MEDIOS, actual.medio),
        'estatus': actual.estatus,
        'estatus_nombre': datos.etiqueta(datos.ESTATUS, actual.estatus),
        'compromiso': actual.fecha_compromiso,
        'vencida': datos.vencida(actual),
        'costo': datos.costo_total(actual),
    } for actual in consulta]

    return render(request, 'mant_flota/vista/ordenes.html', _ctx(
        'ordenes',
        filas=filas,
        filtro_estatus=filtro_estatus,
        filtro_importancia=filtro_importancia,
        total_costo=round(sum(fila['costo'] for fila in filas), 2),
    ))


@rol_requerido(ROL)
def orden(request, folio):
    actual = almacen.orden(folio)
    if actual is None:
        raise Http404('No existe esa orden de trabajo.')

    if request.method == 'POST':
        accion = request.POST.get('accion')
        if accion in ('clasificar', 'estatus', 'material', 'devolver', 'mano_obra'):
            _atender_orden(request, actual)
        return redirect('mant_flota:orden', folio=folio)

    return render(request, 'mant_flota/vista/orden.html', _ctx(
        'orden',
        orden=actual,
        materiales_orden=_materiales(actual),
        inventario=almacen.materiales(),
        empleados=_empleados(),
        historial=_bitacora(actual),
        unidades=almacen.unidades(),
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
        unidad = almacen.unidad(request.POST.get('unidad', ''))
        if unidad is not None:
            actual.unidad_id = unidad.numero_economico
        actual.linea = _texto(request.POST.get('linea'), 20)
        actual.estacion = _texto(request.POST.get('estacion'), 60)
        actual.falla = _texto(request.POST.get('falla'), 400)
        actual.notas = _texto(request.POST.get('notas'), 800)
        actual.medio = _opcion(request.POST.get('medio'), datos.MEDIOS)
        actual.importancia = _opcion(request.POST.get('importancia'), datos.IMPORTANCIAS)
        actual.tipo = _opcion(request.POST.get('tipo'), datos.TIPOS)
        responsable = _empleado_de(request.POST.get('responsable'))
        actual.responsable_id = responsable.pk if responsable else None
        actual.fecha_compromiso = _fecha(request.POST.get('fecha_compromiso'))
        actual.presupuesto = _decimal(request.POST.get('presupuesto'))
        almacen.guardar_orden(actual)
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
            almacen.guardar_orden(actual)
            datos.anotar(
                actual, usuario, nuevo,
                nota or f'Estatus cambiado a {datos.etiqueta(datos.ESTATUS, nuevo)}.',
            )
            messages.success(request, f'La orden quedó en {datos.etiqueta(datos.ESTATUS, nuevo)}.')
        return

    if accion == 'material':
        material = almacen.material(request.POST.get('clave', ''))
        if material is None:
            messages.error(request, 'Elige un material del inventario.')
            return
        cantidad = _entero(request.POST.get('cantidad'))
        error = datos.mover(material, 'salida', cantidad, actual.folio, usuario)
        if error:
            messages.error(request, error)
            return
        almacen.nueva_linea(actual.folio, material, cantidad, timezone.now())
        datos.anotar(
            actual, usuario, actual.estatus,
            'Se cargó material: {} {} de {}.'.format(cantidad, material.unidad, material.nombre),
        )
        messages.success(request, 'Material cargado a la orden y descontado del inventario.')
        return

    if accion == 'devolver':
        indice = _texto(request.POST.get('indice'), 20)
        linea = next((fila for fila in almacen.lineas(actual.folio) if str(fila.id) == indice), None)
        if linea is None:
            messages.error(request, 'No se encontró ese material en la orden.')
            return
        material = almacen.material(linea.clave)
        if material is None:
            messages.error(request, 'Ese material ya no está en el inventario.')
            return
        datos.mover(material, 'entrada', linea.cantidad, actual.folio, usuario)
        datos.anotar(
            actual, usuario, actual.estatus,
            'Se devolvió al inventario: {} de {}.'.format(linea.cantidad, material.nombre),
        )
        almacen.borrar_linea(linea.id)
        messages.success(request, 'Material devuelto al inventario.')
        return

    if accion == 'mano_obra':
        monto = _decimal(request.POST.get('mano_obra'))
        actual.mano_obra = monto
        almacen.guardar_orden(actual)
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
            elif almacen.unidad(numero):
                messages.error(request, f'La unidad {numero} ya está registrada.')
            else:
                operador = _empleado_de(request.POST.get('operador'))
                almacen.guardar_unidad(almacen.Unidad.de_dict({
                    'numero_economico': numero,
                    'tipo': tipo,
                    'linea': _texto(request.POST.get('linea'), 20),
                    'modelo': _texto(request.POST.get('modelo'), 60),
                    'estatus': 'disponible',
                    'operador_id': operador.pk if operador else None,
                    'kilometraje': _entero(request.POST.get('kilometraje')),
                }))
                messages.success(request, f'Unidad {numero} agregada a la flota.')
        elif accion == 'actualizar':
            actual = almacen.unidad(request.POST.get('numero_economico', ''))
            if actual is None:
                messages.error(request, 'No encontré esa unidad.')
            else:
                operador = _empleado_de(request.POST.get('operador'))
                actual.linea = _texto(request.POST.get('linea'), 20)
                actual.modelo = _texto(request.POST.get('modelo'), 60)
                actual.estatus = _opcion(request.POST.get('estatus'), datos.ESTATUS_UNIDAD) or actual.estatus
                actual.operador_id = operador.pk if operador else None
                actual.kilometraje = _entero(request.POST.get('kilometraje'))
                almacen.guardar_unidad(actual)
                messages.success(request, f'Unidad {actual.numero_economico} actualizada.')
        return redirect('mant_flota:unidades')

    abiertas = {}
    for actual in almacen.ordenes():
        if actual.estatus in datos.CERRADOS:
            continue
        abiertas[actual.unidad_id] = abiertas.get(actual.unidad_id, 0) + 1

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
    } for unidad in almacen.unidades()]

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
            elif almacen.material(clave):
                messages.error(request, f'La clave {clave} ya existe; registra una entrada para sumar existencia.')
            else:
                almacen.guardar_material(almacen.Material.de_dict({
                    'clave': clave,
                    'nombre': nombre,
                    'unidad': _texto(request.POST.get('unidad'), 12) or 'pza',
                    'existencia': _entero(request.POST.get('existencia')),
                    'minimo': _entero(request.POST.get('minimo')),
                    'costo_unitario': float(_decimal(request.POST.get('costo'))),
                }))
                messages.success(request, f'Material {clave} agregado al inventario.')
        elif accion == 'entrada':
            material = almacen.material(request.POST.get('clave', ''))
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

    materiales = almacen.materiales()
    filas = [{
        'clave': material.clave,
        'nombre': material.nombre,
        'unidad': material.unidad,
        'existencia': material.existencia,
        'minimo': material.minimo,
        'faltante': max(material.minimo - material.existencia, 0),
        'costo': float(material.costo_unitario),
        'valor': round(material.existencia * float(material.costo_unitario), 2),
    } for material in materiales]

    nombres = {material.clave: material for material in materiales}
    movimientos = []
    for movimiento in almacen.movimientos()[:30]:
        material = nombres.get(movimiento.clave)
        movimientos.append({
            'cuando': movimiento.fecha,
            'tipo': 'Entrada' if movimiento.tipo == 'entrada' else 'Salida',
            'nombre': material.nombre if material else movimiento.clave,
            'cantidad': movimiento.cantidad,
            'unidad': material.unidad if material else '',
            'folio': movimiento.folio or '—',
            'usuario': movimiento.usuario or '—',
        })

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
    for actual in almacen.ordenes():
        refacciones = datos.costo_materiales(actual)
        mano_obra = float(actual.mano_obra or 0)
        filas.append({
            'folio': actual.folio,
            'unidad': actual.unidad_id,
            'estatus': actual.estatus,
            'estatus_nombre': datos.etiqueta(datos.ESTATUS, actual.estatus),
            'refacciones': refacciones,
            'mano_obra': mano_obra,
            'total': round(refacciones + mano_obra, 2),
            'presupuesto': float(actual.presupuesto or 0),
            'desviacion': datos.desviacion(actual),
            'diferencia': _dinero(datos.desviacion(actual)),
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
        'folio': actual.folio,
        'unidad': actual.unidad_id,
        'estatus_nombre': datos.etiqueta(datos.ESTATUS, actual.estatus),
        'tipo_nombre': datos.etiqueta(datos.TIPOS, actual.tipo),
        'entrega': actual.fecha_entrega,
        'costo': datos.costo_total(actual),
        'materiales': len(almacen.lineas(actual.folio)),
        'orden_de': actual.fecha_reporte,
    } for actual in almacen.ordenes() if actual.estatus in ('terminado', 'entregado')]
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
    actual = almacen.orden(folio)
    if actual is None:
        raise Http404('No existe esa orden de trabajo.')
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

"""LÓGICA de Seguridad y jurídico: bandeja de quejas, categorías y notificaciones.

Atención al usuario manda cada reporte con `core.notificaciones.enviar`, así que
llegan como JSON a `notificaciones/seguridad/`. Aquí se leen, se clasifican por
categoría de incidente/urgencia y se pueden derivar a otro departamento.
"""
import json
from datetime import datetime
from pathlib import Path

from django.contrib import messages
from django.shortcuts import redirect, render

from core import notificaciones
from core.decorators import rol_requerido
from core.departamentos import DEPARTAMENTOS

ROL = 'seguridad'

# Mismos tipos que maneja Atención al usuario, más lo que puede llegar suelto.
TIPOS_QUEJA = ('Queja', 'Duda', 'Asesoría', 'Urgencia')
URGENCIAS = ('Baja', 'Media', 'Alta', 'Crítica')
URGENCIAS_ALTAS = ('Alta', 'Crítica')
CLAVE_URGENCIA = {'Baja': 'baja', 'Media': 'media', 'Alta': 'alta', 'Crítica': 'critica'}
ESTADOS = (
    ('todas', 'Todas'),
    ('nuevas', 'Sin leer'),
    ('urgentes', 'Urgentes'),
    ('leidas', 'Leídas'),
)

# Catálogo de categorías de incidente: qué pasó, a quién se sugiere mandarlo,
# urgencia mínima y si debe abrir expediente jurídico.
CATEGORIAS = {
    'fatal': {
        'nombre': 'Accidente con personas fallecidas',
        'destino': 'operativo', 'urgencia': 'Crítica', 'expediente': True,
    },
    'lesiones': {
        'nombre': 'Accidente con personas lesionadas',
        'destino': 'operativo', 'urgencia': 'Crítica', 'expediente': True,
    },
    'choque': {
        'nombre': 'Accidente vehicular sin lesionados',
        'destino': 'flota', 'urgencia': 'Alta', 'expediente': False,
    },
    'infraestructura': {
        'nombre': 'Falla de infraestructura o equipo en vía',
        'destino': 'infra', 'urgencia': 'Alta', 'expediente': False,
    },
    'unidad': {
        'nombre': 'Falla de unidad o material rodante',
        'destino': 'flota', 'urgencia': 'Media', 'expediente': False,
    },
    'riesgo': {
        'nombre': 'Riesgo operativo en vía',
        'destino': 'trafico', 'urgencia': 'Alta', 'expediente': False,
    },
    'personal': {
        'nombre': 'Conducta del personal',
        'destino': 'rh', 'urgencia': 'Media', 'expediente': False,
    },
    'servicio': {
        'nombre': 'Queja de servicio',
        'destino': 'trafico', 'urgencia': 'Baja', 'expediente': False,
    },
    'otro': {
        'nombre': 'Otro / no clasificable',
        'destino': '', 'urgencia': 'Media', 'expediente': False,
    },
}

# Palabras que ayudan a proponer la categoría de una queja que aún no se clasifica.
# El orden importa: lo más grave primero.
PISTAS_CATEGORIA = (
    ('fatal', ('fallec', 'falleci', 'muert', 'sin vida', 'deceso', 'murió', 'murio', 'cadáver', 'cadaver')),
    ('lesiones', ('lesion', 'herid', 'sangr', 'fractur', 'golpead', 'atropell', 'desmay')),
    ('choque', ('choque', 'colisión', 'colision', 'impacto', 'vehícul', 'vehicul', 'automovil')),
    ('infraestructura', ('escalera', 'elevador', 'semáforo', 'semaforo', 'señal', 'senal', 'bache',
                         'andén', 'anden', 'techo', 'filtración', 'filtracion', 'barandal', 'pasamanos')),
    ('unidad', ('falla mecánica', 'falla mecanica', 'tren', 'autobús', 'autobus', 'cabina',
                'bicicleta', 'frenos', 'motor', 'llanta', 'vagón', 'vagon')),
    ('riesgo', ('invasión', 'invasion', 'objeto en vía', 'objeto en via', 'aglomeración',
                'aglomeracion', 'empuj', 'riña', 'rina')),
    ('personal', ('operador', 'chofer', 'conductor', 'guardia', 'policía', 'policia',
                  'groser', 'acoso', 'trato')),
    ('servicio', ('cobro', 'tarjeta', 'saldo', 'recarga', 'información', 'informacion',
                  'espera', 'retraso', 'demora')),
)

MODALIDADES = ('Metro', 'Metrobús', 'Cablebús', 'Ecobici', 'RTP', 'Trolebús', 'Tren Ligero')


def _fecha(valor):
    """2026-12-02T16:45:42 → 02/12/2026 · 16:45 (deja el texto si no parsea)."""
    try:
        return datetime.fromisoformat(valor).strftime('%d/%m/%Y · %H:%M')
    except (TypeError, ValueError):
        return valor or ''


def _evidencia(datos):
    """Los archivos vienen como {'cantidad': n, 'archivos': [...]} o como lista."""
    valor = datos.get('evidencia')
    if isinstance(valor, dict):
        archivos = valor.get('archivos') or []
    elif isinstance(valor, list):
        archivos = valor
    else:
        archivos = []
    return [str(a).strip() for a in archivos if str(a).strip()][:6]


def _categoria(mensaje):
    """Devuelve (clave, es_sugerida). Respeta la categoría ya guardada."""
    datos = mensaje.get('datos') or {}
    clave = datos.get('categoria')
    if clave in CATEGORIAS:
        return clave, False

    texto = ' '.join(str(mensaje.get(campo, '')) for campo in ('asunto', 'descripcion')).lower()
    texto += ' ' + ' '.join(str(datos.get(campo, '')) for campo in (
        'descripcion', 'detalle', 'referencias', 'estacion',
    )).lower()
    for candidata, pistas in PISTAS_CATEGORIA:
        if any(pista in texto for pista in pistas):
            return candidata, True
    return 'otro', True


def _preparar(mensaje):
    """Agrega a cada notificación los campos que la plantilla necesita."""
    datos = mensaje.get('datos') or {}
    tipo = datos.get('tipo') if datos.get('tipo') in TIPOS_QUEJA else 'Nota'
    urgencia = datos.get('urgencia')
    if urgencia not in URGENCIAS:
        # Las quejas de Atención no traen urgencia: se deduce del tipo.
        urgencia = 'Alta' if tipo == 'Urgencia' else 'Media'

    categoria_clave, categoria_sugerida = _categoria(mensaje)
    categoria = CATEGORIAS[categoria_clave]

    mensaje.update({
        'de_nombre': DEPARTAMENTOS.get(mensaje.get('de'), {}).get('nombre', mensaje.get('de', '')),
        'datos': datos,
        'tipo': tipo,
        'urgencia': urgencia,
        'urgencia_clave': CLAVE_URGENCIA[urgencia],
        'folio': mensaje.get('id', ''),
        'fecha_corta': _fecha(mensaje.get('fecha')),
        'modalidad': datos.get('modalidad') or datos.get('sistema', ''),
        'linea': datos.get('linea') or datos.get('línea', ''),
        'estacion': datos.get('estacion', ''),
        'descripcion': datos.get('descripcion') or datos.get('detalle', ''),
        'referencias': datos.get('referencias', ''),
        'reportado_por': datos.get('reportado_por', ''),
        'folio_relacionado': datos.get('folio_relacionado', ''),
        'evidencia': _evidencia(datos),
        'categoria_clave': categoria_clave,
        'categoria_nombre': categoria['nombre'],
        'categoria_sugerida': categoria_sugerida,
        'requiere_expediente': categoria['expediente'],
    })
    return mensaje


def _pasa_filtro(mensaje, estado, tipo, categoria, busqueda):
    if estado == 'nuevas' and mensaje['leida']:
        return False
    if estado == 'leidas' and not mensaje['leida']:
        return False
    if estado == 'urgentes' and mensaje['urgencia'] not in URGENCIAS_ALTAS:
        return False
    if tipo and mensaje['tipo'] != tipo:
        return False
    if categoria and mensaje['categoria_clave'] != categoria:
        return False
    if busqueda:
        texto = ' '.join(str(mensaje.get(clave, '')) for clave in (
            'asunto', 'folio', 'modalidad', 'linea', 'estacion', 'descripcion', 'reportado_por',
        )).lower()
        if busqueda.lower() not in texto:
            return False
    return True


def _enviar(request):
    """Crea la notificación JSON en el buzón del departamento elegido."""
    para = request.POST.get('para', '')
    tipo = request.POST.get('tipo', '')
    urgencia = request.POST.get('urgencia', '')
    categoria = request.POST.get('categoria', '')
    modalidad = request.POST.get('modalidad', '').strip()
    linea = request.POST.get('linea', '').strip()
    estacion = request.POST.get('estacion', '').strip()
    detalle = request.POST.get('detalle', '').strip()

    if para not in DEPARTAMENTOS or para == ROL:
        messages.error(request, 'Elige el departamento al que se enviará la notificación.')
        return
    if tipo not in TIPOS_QUEJA:
        messages.error(request, 'Elige el tipo de queja.')
        return
    if categoria not in CATEGORIAS:
        messages.error(request, 'Elige la categoría del incidente.')
        return
    if urgencia not in URGENCIAS:
        messages.error(request, 'Elige la urgencia de la notificación.')
        return

    # El asunto se arma solo con la categoría y la ubicación: ya no se captura.
    partes = [CATEGORIAS[categoria]['nombre'], modalidad, estacion]
    asunto = ' · '.join(parte for parte in partes if parte)

    datos = {'tipo': tipo, 'urgencia': urgencia, 'categoria': categoria}
    if modalidad:
        datos['modalidad'] = modalidad
    if linea:
        datos['linea'] = linea
    if estacion:
        datos['estacion'] = estacion
    if detalle:
        datos['detalle'] = detalle

    notificaciones.enviar(ROL, para, asunto, datos)
    messages.success(
        request,
        f"Notificación de {tipo.lower()} ({urgencia.lower()}) enviada a "
        f"{DEPARTAMENTOS[para]['nombre']} · {CATEGORIAS[categoria]['nombre']}.",
    )


def _derivar(request, bandeja):
    """Reenvía una queja recibida a otro departamento, conservando su folio."""
    archivo = Path(request.POST.get('archivo', '')).name
    para = request.POST.get('para', '')
    original = next((m for m in bandeja if m['archivo'] == archivo), None)

    if original is None:
        messages.error(request, 'Esa queja ya no está en la bandeja.')
        return
    if para not in DEPARTAMENTOS or para == ROL:
        messages.error(request, 'Elige el departamento al que se derivará la queja.')
        return

    datos = {
        'tipo': original['tipo'] if original['tipo'] in TIPOS_QUEJA else 'Queja',
        'urgencia': original['urgencia'],
        'categoria': original['categoria_clave'],
        'folio_relacionado': original['folio'],
        'origen': original['de_nombre'],
    }
    if original['categoria_sugerida']:
        datos['clasificacion_automatica'] = True
    for clave in ('modalidad', 'linea', 'estacion', 'descripcion', 'reportado_por'):
        if original[clave]:
            datos[clave] = original[clave]

    notificaciones.enviar(ROL, para, f"Seguimiento de queja · {original['asunto']}", datos)
    notificaciones.marcar_leida(ROL, original['archivo'])
    messages.success(
        request,
        f"Queja {original['folio']} derivada a {DEPARTAMENTOS[para]['nombre']}.",
    )


def _clasificar(request):
    """Guarda la categoría elegida dentro del JSON de la queja (en nuestro buzón)."""
    archivo = Path(request.POST.get('archivo', '')).name
    categoria = request.POST.get('categoria', '')

    if categoria not in CATEGORIAS:
        messages.error(request, 'Elige una categoría válida.')
        return

    ruta = notificaciones.BASE / ROL / archivo
    if not ruta.exists():
        messages.error(request, 'Esa queja ya no está en la bandeja.')
        return

    mensaje = json.loads(ruta.read_text(encoding='utf-8'))
    mensaje.setdefault('datos', {})['categoria'] = categoria
    ruta.write_text(json.dumps(mensaje, ensure_ascii=False, indent=2), encoding='utf-8')
    messages.success(request, f"Queja clasificada como {CATEGORIAS[categoria]['nombre']}.")


@rol_requerido(ROL)
def panel(request):
    bandeja = [_preparar(m) for m in notificaciones.leer(ROL)]

    if request.method == 'POST':
        accion = request.POST.get('accion')
        if accion == 'enviar':
            _enviar(request)
        elif accion == 'derivar':
            _derivar(request, bandeja)
        elif accion == 'clasificar':
            _clasificar(request)
        elif accion == 'leida':
            notificaciones.marcar_leida(ROL, request.POST.get('archivo', ''))
            messages.success(request, 'Queja marcada como leída.')
        else:
            messages.error(request, 'Acción no reconocida.')
        return redirect(request.get_full_path())

    estado = request.GET.get('estado', 'todas')
    if estado not in dict(ESTADOS):
        estado = 'todas'
    tipo = request.GET.get('tipo', '')
    categoria = request.GET.get('categoria', '')
    if categoria not in CATEGORIAS:
        categoria = ''
    busqueda = request.GET.get('q', '').strip()

    visibles = [m for m in bandeja if _pasa_filtro(m, estado, tipo, categoria, busqueda)]

    categorias = [
        {'clave': clave, **datos_categoria} for clave, datos_categoria in CATEGORIAS.items()
    ]

    contexto = {
        'depto': DEPARTAMENTOS[ROL],
        'rol': ROL,
        'bandeja': visibles,
        'bandeja_total': len(bandeja),
        'sin_leer': sum(1 for m in bandeja if not m['leida']),
        'urgentes': sum(1 for m in bandeja if m['urgencia'] in URGENCIAS_ALTAS),
        'con_evidencia': sum(1 for m in bandeja if m['evidencia']),
        'con_expediente': sum(1 for m in bandeja if m['requiere_expediente']),
        'destinos': [(k, v['nombre']) for k, v in DEPARTAMENTOS.items() if k != ROL],
        'tipos': TIPOS_QUEJA,
        'urgencias': URGENCIAS,
        'estados': ESTADOS,
        'categorias': categorias,
        'modalidades': MODALIDADES,
        'filtros': {'estado': estado, 'tipo': tipo, 'categoria': categoria, 'q': busqueda},
    }
    return render(request, 'seguridad_juridico/vista/panel.html', contexto)

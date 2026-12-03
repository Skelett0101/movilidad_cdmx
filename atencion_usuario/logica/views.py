"""LÓGICA de Atención al usuario: aquí van las vistas (consultas, formularios, reglas).
La pantalla (HTML) va en la carpeta ../vista/"""
import json
from urllib.parse import quote

from django.http import JsonResponse
from django.views.decorators.http import require_POST

from core import notificaciones
from core.departamentos import DEPARTAMENTOS
from core.views import panel_depto

# Los logotipos y el mapa se traen de internet (Wikimedia Commons), así el
# proyecto no depende de imágenes guardadas en el repositorio.
LOGO = 'https://commons.wikimedia.org/wiki/Special:FilePath/{}?width=160'
MAPA = 'https://commons.wikimedia.org/wiki/Special:FilePath/{}?width=1400'


def _logo(archivo):
    return LOGO.format(quote(archivo))


def _mapa(archivo):
    return MAPA.format(quote(archivo))


# Sistemas de transporte de la Ciudad de México para el selector superior.
SISTEMAS = [
    {
        'clave': 'metro',
        'nombre': 'Metro',
        'ini': 'M',
        'color': '#E85A0C',
        'logo': _logo('Logo del Metro de la Ciudad de México.svg'),
        'estaciones': [
            'Zócalo/Tenochtitlan', 'Bellas Artes', 'Hidalgo', 'Balderas', 'Insurgentes',
            'Pino Suárez', 'Tacubaya', 'Pantitlán', 'Chabacano', 'Universidad',
            'Observatorio', 'El Rosario', 'Indios Verdes', 'Constitución de 1917',
        ],
    },
    {
        'clave': 'metrobus',
        'nombre': 'Metrobús',
        'ini': 'MB',
        'color': '#D2112D',
        'logo': _logo('Logo del Metrobús.svg'),
        'estaciones': [
            'Glorieta de Insurgentes', 'Reforma', 'Hamburgo', 'Sonora', 'Buenavista',
            'El Caminero', 'Indios Verdes', 'San Lázaro', 'Doctor Gálvez',
        ],
    },
    {
        'clave': 'cablebus',
        'nombre': 'Cablebús',
        'ini': 'CB',
        'color': '#8A3F96',
        'logo': _logo('Logo del Cablebús.svg'),
        'estaciones': [
            'Indios Verdes', 'Cuautepec', 'Tlalpexco', 'Campos Revolución',
            'Santa Martha', 'Constitución de 1917', 'Vasco de Quiroga', 'Los Pinos',
        ],
    },
    {
        'clave': 'ecobici',
        'nombre': 'Ecobici',
        'ini': 'EB',
        'color': '#009A44',
        'logo': _logo('Movilidad Integrada - EcoBici.svg'),
        'estaciones': [
            'Reforma', 'Polanco', 'Condesa', 'Roma Norte', 'Centro Histórico',
            'Del Valle', 'Nápoles', 'Juárez',
        ],
    },
    {
        'clave': 'rtp',
        'nombre': 'RTP',
        'ini': 'RTP',
        'color': '#7CB82F',
        'logo': _logo('Movilidad Integrada - Red de Autobuses de la CDMX.svg'),
        'estaciones': [
            'Tacubaya', 'Chapultepec', 'Balderas', 'La Villa', 'Tepito',
            'Ciudad Universitaria', 'Santa Fe', 'Pantitlán',
        ],
    },
    {
        'clave': 'trolebus',
        'nombre': 'Trolebús',
        'ini': 'TB',
        'color': '#0059A6',
        'logo': _logo('TrolebusCDMX.png'),
        'estaciones': [
            'Eje Central', 'Tasqueña', 'Ciudad Universitaria', 'Misterios',
            'Chapultepec', 'San Antonio Abad', 'Villa Coapa',
        ],
    },
    {
        'clave': 'trenligero',
        'nombre': 'Tren Ligero',
        'ini': 'TL',
        'color': '#0F9BBF',
        'logo': _logo('TrenLigeroCDMX.png'),
        'estaciones': [
            'Tasqueña', 'Huipulco', 'Estadio Azteca', 'Xochimilco', 'La Noria',
            'Tepepan', 'Periférico',
        ],
    },
]

# Mapa de la red (imagen que se abre desde el icono con forma de mapa).
MAPA_RED = _mapa('Mapa STC Metro Movilidad Integrada2024.jpg')

# Tipos de atención que acepta el reporte.
TIPOS = ('Queja', 'Duda', 'Asesoría', 'Urgencia')


def panel(request):
    """Página PÚBLICA del módulo: la usa el cliente, sin cuenta ni contraseña.

    Por eso no lleva @rol_requerido('atencion'): cualquiera que abra
    /atencion/ ve el formulario de reporte. Los departamentos internos
    (Seguridad, Tráfico, etc.) sí siguen protegidos con su rol.
    """
    extra = {'sistemas': SISTEMAS, 'mapa_red': MAPA_RED}
    return panel_depto(request, 'atencion', 'atencion_usuario/vista/panel.html', extra)


@require_POST
def enviar_reporte(request):
    """Manda el reporte revisado a Seguridad y jurídico como notificación JSON.

    El mensaje queda en notificaciones/seguridad/<fecha>_atencion_a_seguridad_<id>.json
    y aparece en la bandeja del departamento de destino.

    También es público: el cliente manda su reporte sin iniciar sesión y se
    identifica como 'Cliente (sin sesión)' cuando no hay usuario.
    """
    try:
        datos = json.loads(request.body.decode('utf-8') or '{}')
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({'ok': False, 'mensaje': 'Solicitud inválida.'}, status=400)

    clave = (datos.get('sistema') or '').strip()
    sistema = next((s for s in SISTEMAS if s['clave'] == clave), None)
    tipo = (datos.get('tipo') or '').strip()
    descripcion = (datos.get('descripcion') or '').strip()
    estacion = (datos.get('estacion') or '').strip()
    referencias = (datos.get('referencias') or '').strip()
    evidencia = [str(nombre).strip() for nombre in (datos.get('evidencia') or []) if str(nombre).strip()][:6]

    if sistema is None:
        return JsonResponse({'ok': False, 'mensaje': 'Elige el sistema de transporte.'}, status=400)
    if tipo not in TIPOS:
        return JsonResponse({'ok': False, 'mensaje': 'Elige el tipo de atención.'}, status=400)
    if len(descripcion) < 10:
        return JsonResponse({'ok': False, 'mensaje': 'Describe los hechos con al menos 10 caracteres.'}, status=400)
    if not estacion:
        return JsonResponse({'ok': False, 'mensaje': 'Escribe la estación o el punto de referencia.'}, status=400)

    if request.user.is_authenticated:
        reportado_por = request.user.get_full_name() or request.user.username
    else:
        reportado_por = 'Cliente (sin sesión)'

    destino = DEPARTAMENTOS['seguridad']
    mensaje = notificaciones.enviar(
        'atencion', 'seguridad',
        f'Reporte de {tipo.lower()} · {sistema["nombre"]} · {estacion}',
        {
            'sistema': sistema['nombre'],
            'sistema_clave': sistema['clave'],
            'tipo': tipo,
            'estacion': estacion,
            'descripcion': descripcion,
            'referencias': referencias,
            'evidencia': {'cantidad': len(evidencia), 'archivos': evidencia},
            'reportado_por': reportado_por,
        },
    )
    return JsonResponse({
        'ok': True,
        'folio': mensaje['id'],
        'destino': destino['nombre'],
        'mensaje': f'Reporte enviado a {destino["nombre"]}.',
    })

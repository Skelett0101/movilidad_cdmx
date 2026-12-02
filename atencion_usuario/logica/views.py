"""LÓGICA de Atención al usuario: aquí van las vistas (consultas, formularios, reglas).
La pantalla (HTML) va en la carpeta ../vista/"""
from urllib.parse import quote

from core.decorators import rol_requerido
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


@rol_requerido('atencion')
def panel(request):
    # Para enviar una notificación a otro departamento:
    #   from core.notificaciones import enviar
    #   enviar('atencion', 'flota', 'Asunto', {'clave': 'valor'})
    extra = {'sistemas': SISTEMAS, 'mapa_red': MAPA_RED}
    return panel_depto(request, 'atencion', 'atencion_usuario/vista/panel.html', extra)

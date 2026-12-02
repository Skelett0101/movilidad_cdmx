"""LÓGICA de Tráfico y control: aquí van las vistas (consultas, formularios, reglas).
La pantalla (HTML) va en la carpeta ../vista/"""
from core.decorators import rol_requerido
from core.views import panel_depto


@rol_requerido('trafico')
def panel(request):
    # Para enviar una notificación a otro departamento:
    #   from core.notificaciones import enviar
    #   enviar('trafico', 'flota', 'Asunto', {'clave': 'valor'})
    return panel_depto(request, 'trafico', 'trafico_control/vista/panel.html')

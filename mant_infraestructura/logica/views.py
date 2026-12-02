"""LÓGICA de Mantenimiento de infraestructura: aquí van las vistas (consultas, formularios, reglas).
La pantalla (HTML) va en la carpeta ../vista/"""
from core.decorators import rol_requerido
from core.views import panel_depto


@rol_requerido('infra')
def panel(request):
    # Para enviar una notificación a otro departamento:
    #   from core.notificaciones import enviar
    #   enviar('infra', 'flota', 'Asunto', {'clave': 'valor'})
    return panel_depto(request, 'infra', 'mant_infraestructura/vista/panel.html')

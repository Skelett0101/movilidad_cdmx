"""LÓGICA de Ingeniería y proyectos: aquí van las vistas (consultas, formularios, reglas).
La pantalla (HTML) va en la carpeta ../vista/"""
from core.decorators import rol_requerido
from core.views import panel_depto


@rol_requerido('ingenieria')
def panel(request):
    # Para enviar una notificación a otro departamento:
    #   from core.notificaciones import enviar
    #   enviar('ingenieria', 'flota', 'Asunto', {'clave': 'valor'})
    return panel_depto(request, 'ingenieria', 'ingenieria_proyectos/vista/panel.html')

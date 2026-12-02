"""LÓGICA de Personal operativo de ruta: aquí van las vistas (consultas, formularios, reglas).
La pantalla (HTML) va en la carpeta ../vista/"""
from core.decorators import rol_requerido
from core.views import panel_depto


@rol_requerido('operativo')
def panel(request):
    # Para enviar una notificación a otro departamento:
    #   from core.notificaciones import enviar
    #   enviar('operativo', 'flota', 'Asunto', {'clave': 'valor'})
    return panel_depto(request, 'operativo', 'personal_operativo/vista/panel.html')

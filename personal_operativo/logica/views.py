"""LÓGICA de Personal operativo de ruta."""
import json
from django.db import connection
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST

from core.decorators import rol_requerido
from core.notificaciones import enviar
from core.views import panel_depto
from .agente import AgenteOperativoRuta


@rol_requerido('operativo')
def panel(request):
    return panel_depto(request, 'operativo', 'personal_operativo/vista/panel.html')


@rol_requerido('operativo')
def operadores(request):
    return panel_depto(request, 'operativo', 'personal_operativo/vista/operadores.html')


@rol_requerido('operativo')
def credencial(request):
    return panel_depto(request, 'operativo', 'personal_operativo/vista/credencial.html')


@rol_requerido('operativo')
@require_GET
def empleados_rh_api(request):
    """Consulta en solo lectura los empleados del área Personal operativo en MariaDB."""
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT numero_empleado, nombre, apellidos, puesto, area, fecha_ingreso, estatus
                FROM rh_empleado
                WHERE area = %s
                ORDER BY id ASC
                """,
                ['Personal operativo'],
            )
            filas = cursor.fetchall()

        empleados = [
            {
                'id': fila[0],
                'nombre': f'{fila[1]} {fila[2]}'.strip(),
                'puesto': fila[3],
                'area': fila[4],
                'fechaIngreso': fila[5].isoformat() if hasattr(fila[5], 'isoformat') else str(fila[5] or ''),
                'estatusRh': fila[6],
            }
            for fila in filas
        ]
        return JsonResponse({'ok': True, 'empleados': empleados})
    except Exception as exc:
        return JsonResponse({'ok': False, 'error': str(exc), 'empleados': []}, status=200)


@rol_requerido('operativo')
@require_POST
def agente_api(request):
    try:
        body = json.loads(request.body.decode('utf-8'))
    except json.JSONDecodeError:
        return JsonResponse({'error': 'JSON inválido'}, status=400)

    prompt = body.get('prompt', '')
    operadores_lista = body.get('operadores', [])
    asignaciones_lista = body.get('asignaciones', [])

    agente = AgenteOperativoRuta()
    resultado = agente.ejecutar_instruccion(prompt, operadores_lista, asignaciones_lista)

    notif = resultado.get('notificacion')
    if notif:
        try:
            enviar('operativo', notif['destino'], notif['asunto'], notif['payload'])
        except Exception:
            pass

    return JsonResponse(resultado)
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from . import notificaciones
from .departamentos import DEPARTAMENTOS


@login_required
def redirigir(request):
    """Después del login: manda a cada usuario al departamento de su rol."""
    if request.user.is_superuser:
        return redirect('/admin/')
    depto = DEPARTAMENTOS.get(request.user.rol)
    return redirect(depto['url']) if depto else redirect('/sin-rol/')


@login_required
def sin_rol(request):
    return render(request, 'core/sin_rol.html')


def panel_depto(request, rol, plantilla, extra=None):
    """Panel base de un departamento: bandeja de notificaciones + formulario para enviar.
    Cada departamento lo llama desde su views.py y agrega su propio contenido en su plantilla."""
    depto = DEPARTAMENTOS[rol]

    if request.method == 'POST':
        accion = request.POST.get('accion')
        if accion == 'enviar':
            para = request.POST.get('para', '')
            asunto = request.POST.get('asunto', '').strip()
            detalle = request.POST.get('detalle', '').strip()
            if para in DEPARTAMENTOS and para != rol and asunto:
                datos = {'detalle': detalle} if detalle else {}
                notificaciones.enviar(rol, para, asunto, datos)
                messages.success(request, f"Notificación enviada a {DEPARTAMENTOS[para]['nombre']}.")
            else:
                messages.error(request, 'Elige otro departamento y escribe un asunto.')
        elif accion == 'leida':
            notificaciones.marcar_leida(rol, request.POST.get('archivo', ''))
        return redirect(request.path)

    bandeja = notificaciones.leer(rol)
    for m in bandeja:
        m['de_nombre'] = DEPARTAMENTOS.get(m['de'], {}).get('nombre', m['de'])
    contexto = {
        'depto': depto,
        'rol': rol,
        'bandeja': bandeja,
        'sin_leer': sum(1 for m in bandeja if not m['leida']),
        'destinos': [(k, v['nombre']) for k, v in DEPARTAMENTOS.items() if k != rol],
    }
    contexto.update(extra or {})
    return render(request, plantilla, contexto)

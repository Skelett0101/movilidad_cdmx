import json
import re

from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from . import notificaciones
from .departamentos import DEPARTAMENTOS
from .models import Usuario


def _json_body(request):
    try:
        return json.loads(request.body.decode('utf-8') or '{}')
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


@require_POST
def api_login(request):
    """Autentica al usuario vía JSON y devuelve la URL de redirección según su rol."""
    data = _json_body(request)
    if data is None:
        return JsonResponse({'message': 'Solicitud inválida.'}, status=400)

    usuario = (data.get('usuario') or '').strip()
    password = data.get('password') or ''
    if not usuario or not password:
        return JsonResponse({'message': 'Escribe tu nombre de usuario y contraseña.'}, status=400)

    user = authenticate(request, username=usuario, password=password)
    if user is None:
        return JsonResponse({'message': 'Usuario o contraseña incorrectos.'}, status=401)
    if not user.is_active:
        return JsonResponse({'message': 'Esta cuenta está desactivada.'}, status=403)

    login(request, user)
    return JsonResponse({
        'ok': True,
        'nombre': user.get_full_name() or user.username,
        'redirect': '/redirigir/',
    })


@require_POST
def api_register(request):
    """Crea un usuario nuevo en core_usuario y abre su sesión."""
    data = _json_body(request)
    if data is None:
        return JsonResponse({'message': 'Solicitud inválida.'}, status=400)

    nombre = (data.get('nombre') or '').strip()
    apellidos = (data.get('apellidos') or '').strip()
    usuario = (data.get('usuario') or '').strip()
    password = data.get('password') or ''
    terminos = bool(data.get('terminos'))

    if not nombre or not apellidos:
        return JsonResponse({'message': 'Escribe tu nombre y apellidos.'}, status=400)
    if not re.fullmatch(r'[A-Za-z0-9._-]{3,20}', usuario):
        return JsonResponse({
            'message': 'Usa de 3 a 20 caracteres: letras, números, punto, guion o guion bajo.'
        }, status=400)
    if len(password) < 8 or not re.search(r'\d', password) or not re.search(r'[A-Za-z]', password):
        return JsonResponse({'message': 'Mínimo 8 caracteres, con letras y números.'}, status=400)
    if not terminos:
        return JsonResponse({'message': 'Debes aceptar los términos para continuar.'}, status=400)
    if Usuario.objects.filter(username=usuario).exists():
        return JsonResponse({'message': 'Ese nombre de usuario ya está registrado.'}, status=400)

    user = Usuario.objects.create_user(
        username=usuario,
        password=password,
        first_name=nombre,
        last_name=apellidos,
    )
    login(request, user)
    return JsonResponse({
        'ok': True,
        'nombre': user.get_full_name() or user.username,
        'redirect': '/redirigir/',
    }, status=201)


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

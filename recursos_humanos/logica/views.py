"""LÓGICA de Recursos humanos: consultas y reglas. Las pantallas están en ../vista/"""
from django.db.models import Avg, Sum
from django.shortcuts import render

from core.decorators import rol_requerido
from core.departamentos import DEPARTAMENTOS

from .models import ClimaLaboral, Contratacion, Empleado, Evaluacion, Nomina, Pago

ROL = 'rh'


def _ctx(seccion, **extra):
    return {'depto': DEPARTAMENTOS[ROL], 'seccion': seccion, **extra}


@rol_requerido(ROL)
def contrataciones(request):
    filas = Contratacion.objects.select_related('empleado').order_by('-fecha_inicio')
    return render(request, 'recursos_humanos/vista/contrataciones.html', _ctx('contrataciones', filas=filas))


@rol_requerido(ROL)
def pagos(request):
    filas = Pago.objects.select_related('empleado').order_by('-fecha_pago')
    total = filas.aggregate(t=Sum('monto'))['t']
    return render(request, 'recursos_humanos/vista/pagos.html', _ctx('pagos', filas=filas, total=total))


@rol_requerido(ROL)
def nominas(request):
    filas = Nomina.objects.select_related('empleado').order_by('-periodo_inicio', 'empleado__numero_empleado')
    total = filas.aggregate(t=Sum('neto'))['t']
    return render(request, 'recursos_humanos/vista/nominas.html', _ctx('nominas', filas=filas, total=total))


@rol_requerido(ROL)
def evaluaciones(request):
    filas = Evaluacion.objects.select_related('empleado').order_by('-calificacion_final')
    return render(request, 'recursos_humanos/vista/evaluaciones.html', _ctx('evaluaciones', filas=filas))


@rol_requerido(ROL)
def clima(request):
    filas = ClimaLaboral.objects.order_by('-fecha')
    return render(request, 'recursos_humanos/vista/clima.html', _ctx('clima', filas=filas))


# ───────── Panel unificado (una sola pantalla): estado + acciones ─────────
import json
import re
from datetime import date, timedelta
from decimal import Decimal as D

from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from core import notificaciones as nt

DESTINOS = ('ingenieria', 'operativo')  # claves de core/departamentos.py


def _f(x):
    return x.isoformat() if x else ''


def estado():
    """Todo lo que pinta el panel, leído de las tablas rh_* y del buzón de core."""
    return {
        'emp': [dict(id=e.id, num=e.numero_empleado, nombre=e.nombre, apellidos=e.apellidos, puesto=e.puesto, area=e.area,
                     ingreso=_f(e.fecha_ingreso), salario=float(e.salario_mensual), estatus=e.estatus) for e in Empleado.objects.all()],
        'con': [dict(id=c.id, emp=c.empleado_id, tipo=c.tipo_contrato, ini=_f(c.fecha_inicio), fin=_f(c.fecha_fin), puesto=c.puesto,
                     salario=float(c.salario_mensual), estatus=c.estatus) for c in Contratacion.objects.all()],
        'nom': [dict(id=n.id, emp=n.empleado_id, pi=_f(n.periodo_inicio), pf=_f(n.periodo_fin), base=float(n.sueldo_base), per=float(n.percepciones),
                     ded=float(n.deducciones), neto=float(n.neto), pago=_f(n.fecha_pago), estatus=n.estatus) for n in Nomina.objects.all()],
        'pag': [dict(id=p.id, emp=p.empleado_id, concepto=p.concepto, monto=float(p.monto), fecha=_f(p.fecha_pago), metodo=p.metodo) for p in Pago.objects.all()],
        'eva': [dict(id=x.id, emp=x.empleado_id, periodo=x.periodo, pu=x.puntualidad, ca=x.calidad_trabajo, eq=x.trabajo_equipo,
                     final=float(x.calificacion_final), evaluador=x.evaluador, com=x.comentarios or '') for x in Evaluacion.objects.all()],
        'cli': [dict(id=x.id, fecha=_f(x.fecha), area=x.area, sa=x.satisfaccion, co=x.comunicacion, am=x.ambiente, com=x.comentario or '')
                for x in ClimaLaboral.objects.all()],
        'not': [dict(id=m['archivo'], de=DEPARTAMENTOS.get(m['de'], {}).get('nombre', m['de']), asunto=m['asunto'], fecha=m['fecha'],
                     leida=m['leida'], datos={k: str(v) for k, v in (m.get('datos') or {}).items()}) for m in nt.leer(ROL)],
    }


ACC = {}


def accion(f):
    ACC[f.__name__] = f
    return f


def _quincena(h):
    if h.day <= 15:
        return h.replace(day=1), h.replace(day=15)
    return h.replace(day=16), (h.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)


def _siguiente_num():
    """Siguiente número de empleado con el formato de la BD: E-001, E-002…"""
    mayor = 0
    for n in Empleado.objects.values_list('numero_empleado', flat=True):
        m = re.fullmatch(r'E-(\d+)', n or '')
        if m:
            mayor = max(mayor, int(m.group(1)))
    return f'E-{mayor + 1:03d}'


@accion
def emp_guardar(d):
    sal = D(str(d['salario']))
    emp = dict(nombre=d['nombre'], apellidos=d['apellidos'], puesto=d['puesto'], area=d['area'], salario_mensual=sal)
    con = dict(tipo_contrato=d['tipo'], fecha_inicio=d['ini'], fecha_fin=d.get('fin') or None, puesto=d['puesto'], salario_mensual=sal)
    if d.get('id'):
        Empleado.objects.filter(pk=d['id']).update(**emp)
        Contratacion.objects.filter(empleado_id=d['id']).update(**con)
        return
    # Alta: aparece de inmediato en Contratación, Nóminas, Pagos y Evaluación.
    e = Empleado.objects.create(numero_empleado=(d.get('num') or '').strip() or _siguiente_num(),
                                fecha_ingreso=d['ini'], estatus='activo', **emp)
    Contratacion.objects.create(empleado=e, estatus='vigente', **con)
    hoy = date.today()
    ini, fin = _quincena(hoy)
    base = sal / 2
    per, ded = (base * D('0.05')).quantize(D('0.01')), (base * D('0.12')).quantize(D('0.01'))
    neto = base + per - ded
    Nomina.objects.create(empleado=e, periodo_inicio=ini, periodo_fin=fin, sueldo_base=base, percepciones=per,
                          deducciones=ded, neto=neto, fecha_pago=fin, estatus='pendiente')
    Pago.objects.create(empleado=e, concepto='Pago inicial de alta', monto=neto, fecha_pago=fin, metodo='Transferencia')
    Evaluacion.objects.create(empleado=e, periodo=f"{hoy.year}-S{1 if hoy.month <= 6 else 2}", puntualidad=0,
                              calidad_trabajo=0, trabajo_equipo=0, calificacion_final=0, evaluador='')


@accion
def emp_eliminar(d):
    # rh_contratacion, rh_nomina, rh_pago y rh_evaluacion tienen ON DELETE CASCADE hacia rh_empleado.
    Empleado.objects.filter(pk=d['id']).delete()


@accion
def nom_toggle(d):
    n = Nomina.objects.get(pk=d['id'])
    n.estatus = 'pendiente' if n.estatus == 'pagada' else 'pagada'
    n.save(update_fields=['estatus'])


@accion
def eva_guardar(d):
    p, c, t = int(d['pu']), int(d['ca']), int(d['eq'])
    Evaluacion.objects.filter(pk=d['id']).update(
        periodo=d['periodo'], puntualidad=p, calidad_trabajo=c, trabajo_equipo=t,
        calificacion_final=(D(p + c + t) / 3).quantize(D('0.01')), evaluador=d['evaluador'], comentarios=d.get('com') or None)


@accion
def cli_guardar(d):
    ClimaLaboral.objects.filter(pk=d['id']).update(
        fecha=d['fecha'], satisfaccion=int(d['sa']), comunicacion=int(d['co']), ambiente=int(d['am']), comentario=d.get('com') or None)


@accion
def not_enviar(d):
    if d['para'] not in DESTINOS:
        raise ValueError('Destino no válido')
    datos = {'detalle': d.get('mensaje') or '—', **{k: str(v) for k, v in (d.get('extra') or {}).items()}}
    nt.enviar(ROL, d['para'], d['asunto'], datos)


@accion
def not_leer(d):
    nt.marcar_leida(ROL, d['id'])


@rol_requerido(ROL)
@ensure_csrf_cookie
def panel(request):
    return render(request, 'recursos_humanos/vista/panel.html', _ctx('panel', estado=estado()))


@rol_requerido(ROL)
@require_POST
def api(request):
    try:
        p = json.loads(request.body)
        with transaction.atomic():
            ACC[p['a']](p.get('d') or {})
        return JsonResponse(estado())
    except Exception as e:  # noqa: BLE001  (el panel muestra el mensaje)
        return JsonResponse({'error': str(e)}, status=400)

"""LÓGICA de Recursos humanos: consultas y reglas. Las pantallas están en ../vista/"""
from django.db.models import Avg, Sum
from django.shortcuts import render

from core.decorators import rol_requerido
from core.departamentos import DEPARTAMENTOS
from core.views import panel_depto

from .models import ClimaLaboral, Contratacion, Empleado, Evaluacion, Nomina, Pago

ROL = 'rh'


def _ctx(seccion, **extra):
    return {'depto': DEPARTAMENTOS[ROL], 'seccion': seccion, **extra}


@rol_requerido(ROL)
def panel(request):
    clima = ClimaLaboral.objects.aggregate(a=Avg('satisfaccion'), b=Avg('comunicacion'), c=Avg('ambiente'))
    valores = [v for v in clima.values() if v is not None]
    extra = {
        'total_empleados': Empleado.objects.filter(estatus='activo').count(),
        'contratos_vigentes': Contratacion.objects.filter(estatus='vigente').count(),
        'nominas_pendientes': Nomina.objects.filter(estatus='pendiente').count(),
        'prom_evaluacion': Evaluacion.objects.aggregate(p=Avg('calificacion_final'))['p'],
        'prom_clima': (sum(valores) / len(valores)) if valores else None,
    }
    return panel_depto(request, ROL, 'recursos_humanos/vista/panel.html', extra)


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

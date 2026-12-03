import json
from django.contrib import messages
from django.shortcuts import redirect

from core.decorators import rol_requerido
from core.notificaciones import BASE as NOTIF_BASE, enviar, leer, marcar_leida
from core.views import panel_depto


def _nombre_ruta(ruta_id):
    nombres = {
        "m1": "Línea 1", "m2": "Línea 2", "m3": "Línea 3",
        "mA": "Línea A (Extensión)", "mB": "Línea B (Extensión)",
        "mb1": "Línea 1", "cb1": "Línea 1", "cb2": "Línea 2",
        "tl": "Tren Ligero", "tr1": "Eje Central",
        "sub": "Tren Suburbano", "rtp1": "Corredor Reforma",
    }
    return nombres.get(ruta_id, ruta_id)


def _incidentes_seguridad():
    """Obtiene los reportes recibidos de 'seguridad' con solo los campos visibles."""
    incidentes = []
    for m in leer("ingenieria"):
        if m.get("de") == "seguridad":
            d = m.get("datos", {})
            incidentes.append({
                "id": m.get("id", ""),
                "archivo": m.get("archivo", ""),
                "asunto": m.get("asunto", ""),
                "fecha": m.get("fecha", "").replace("T", " "),
                "tipo": d.get("tipo", "Urgencia"),
                "urgencia": d.get("urgencia", "Baja"),
                "modalidad": d.get("modalidad", "Sin especificar"),
                "linea": d.get("linea", ""),
                "estacion": d.get("estacion", ""),
                "detalle": d.get("detalle", ""),
            })
    return incidentes


@rol_requerido("ingenieria")
def panel(request):
    if request.method == "POST":
        accion = request.POST.get("accion")

        if accion == "ruta_alterna":
            linea = _nombre_ruta(request.POST.get("linea", ""))
            motivo = request.POST.get("motivo", "")
            observaciones = request.POST.get("observaciones", "")
            tramo = request.POST.get("tramo_alterno", "[]")

            try:
                est_list = json.loads(request.POST.get("estaciones_afectadas", "[]"))
                estaciones_txt = ", ".join(e.get("estacion", "") for e in est_list) or "Ninguna"
            except Exception:
                estaciones_txt = "No especificadas"

            datos = {
                "tipo": "Ruta alterna",
                "linea": linea,
                "estaciones_afectadas": estaciones_txt,
                "motivo": motivo,
                "tramo": tramo,
            }
            if observaciones:
                datos["detalle"] = observaciones

            enviar("ingenieria", "trafico", f"Ruta alterna · {linea}", datos)
            messages.success(request, "Ruta alterna guardada y enviada a Tráfico.")
            return redirect("ingenieria_proyectos:panel")

        if accion == "aviso_visto":
            archivo = request.POST.get("id")
            if archivo:
                marcar_leida("ingenieria", archivo)
            return redirect("ingenieria_proyectos:panel")

    avisos = [
        {
            "id": m["archivo"],
            "titulo": m.get("asunto", "Mantenimiento finalizado"),
            "detalle": " · ".join(f"{k}: {v}" for k, v in m.get("datos", {}).items()),
        }
        for m in leer("ingenieria")
        if not m.get("leida")
    ]

    return panel_depto(
        request,
        "ingenieria",
        "ingenieria_proyectos/vista/panel.html",
        {"seccion_activa": "panel", "avisos": avisos},
    )


@rol_requerido("ingenieria")
def reporte_mantenimiento(request):
    if request.method == "POST" and request.POST.get("accion") == "mantenimiento":
        destino = request.POST.get("departamento_destino", "")
        modalidad = request.POST.get("modalidad", "Sin especificar")
        linea = _nombre_ruta(request.POST.get("linea", ""))
        estacion = request.POST.get("estacion", "")
        urgencia = request.POST.get("urgencia", "Baja")
        motivo = request.POST.get("motivo", "Urgencia")
        observaciones = request.POST.get("observaciones", "")

        datos = {
            "tipo": motivo,
            "urgencia": urgencia,
            "modalidad": modalidad,
            "linea": linea,
            "estacion": estacion,
            "detalle": observaciones,
        }

        asunto = f"{motivo} ({urgencia}) · {modalidad} · {linea} · {estacion}"
        enviar("ingenieria", destino, asunto, datos)
        messages.success(request, f"Reporte de mantenimiento enviado a {destino}.")
        return redirect("ingenieria_proyectos:ingenieria_mtto")

    return panel_depto(
        request,
        "ingenieria",
        "ingenieria_proyectos/vista/Mtto.html",
        {
            "seccion_activa": "mantenimiento",
            "incidentes_seguridad": _incidentes_seguridad(),
        },
    )


@rol_requerido("ingenieria")
def reporte_rh(request):
    if request.method == "POST" and request.POST.get("accion") == "rh":
        modalidad = request.POST.get("modalidad", "Sin especificar")
        linea = _nombre_ruta(request.POST.get("linea", ""))
        estacion = request.POST.get("estacion", "")
        area = request.POST.get("tipo_mantenimiento", "")
        urgencia = request.POST.get("urgencia", "Baja")
        motivo = request.POST.get("motivo", "Urgencia")
        materiales = request.POST.get("materiales", "")
        gasto = request.POST.get("dinero_gastado") or "0.00"
        observaciones = request.POST.get("observaciones", "")
        personal = ", ".join(request.POST.getlist("personal_flotas"))

        datos = {
            "tipo": motivo,
            "urgencia": urgencia,
            "modalidad": modalidad,
            "linea": linea,
            "estacion": estacion,
            "area": "Flotas" if area == "flotas" else "Vías",
            "dinero_gastado": f"${gasto} MXN",
            "detalle": observaciones,
        }
        if materiales:
            datos["materiales"] = materiales
        if personal:
            datos["personal_flotas"] = personal

        asunto = f"RH · {motivo} ({urgencia}) · {modalidad} · {linea} · {estacion}"
        enviar("ingenieria", "rh", asunto, datos)
        messages.success(request, "Reporte de RH enviado correctamente.")
        return redirect("ingenieria_proyectos:ingenieria_rh")

    return panel_depto(
        request,
        "ingenieria",
        "ingenieria_proyectos/vista/Rh.html",
        {
            "seccion_activa": "rh",
            "incidentes_seguridad": _incidentes_seguridad(),
        },
    )


@rol_requerido("ingenieria")
def reporte_trafico(request):
    if request.method == "POST" and request.POST.get("accion") == "trafico":
        modalidad = request.POST.get("modalidad", "Sin especificar")
        linea = _nombre_ruta(request.POST.get("linea", ""))
        estacion = request.POST.get("estacion") or "Toda la línea"
        urgencia = request.POST.get("urgencia", "Baja")
        motivo = request.POST.get("motivo", "Urgencia")
        operacion_desde = request.POST.get("operacion_desde", "").replace("T", " ")
        mensaje = request.POST.get("mensaje", "")
        observaciones = request.POST.get("observaciones", "")

        detalle_completo = mensaje
        if observaciones:
            detalle_completo += f" | Obs: {observaciones}"

        datos = {
            "tipo": motivo,
            "urgencia": urgencia,
            "modalidad": modalidad,
            "linea": linea,
            "estacion": estacion,
            "operacion_desde": operacion_desde,
            "detalle": detalle_completo,
        }

        asunto = f"{motivo} ({urgencia}) · {modalidad} · {linea}"
        enviar("ingenieria", "trafico", asunto, datos)
        messages.success(request, "Notificación enviada a Tráfico.")
        return redirect("ingenieria_proyectos:ingenieria_trafico")

    return panel_depto(
        request,
        "ingenieria",
        "ingenieria_proyectos/vista/trafico.html",
        {
            "seccion_activa": "trafico",
            "incidentes_seguridad": _incidentes_seguridad(),
        },
    )


@rol_requerido("ingenieria")
def seguimiento(request):
    reportes = []
    if NOTIF_BASE.exists():
        for archivo in sorted(NOTIF_BASE.glob("*/*_ingenieria_a_*.json"), reverse=True):
            try:
                m = json.loads(archivo.read_text(encoding="utf-8"))
                para = m.get("para", "")
                if para in ("rh", "trafico"):
                    continue
                datos = m.get("datos", {})
                tipo = "flotas" if "flota" in para else "vias"
                estado = "finalizado" if m.get("leida") else "en_proceso"
                reportes.append({
                    "id": m.get("id", archivo.stem),
                    "tipo": tipo,
                    "estacion": datos.get("estacion", ""),
                    "linea": f"{datos.get('modalidad', '')} · {datos.get('linea', '')}".strip(" ·"),
                    "estado": estado,
                    "motivo": f"[{datos.get('urgencia', '')}] {datos.get('tipo', '')}".strip(),
                    "observaciones": datos.get("detalle", ""),
                    "fecha": m.get("fecha", "").replace("T", " "),
                    "aviso_leido": m.get("leida", False),
                    "historial": [
                        {
                            "estado": "en_proceso",
                            "fecha": m.get("fecha", "").replace("T", " "),
                            "usuario": "Ingeniería de Proyectos",
                            "nota": f"Reporte enviado a {para}.",
                        }
                    ],
                })
            except Exception:
                continue

    return panel_depto(
        request,
        "ingenieria",
        "ingenieria_proyectos/vista/Historial.html",
        {"seccion_activa": "seguimiento", "reportes_mantenimiento": reportes},
    )
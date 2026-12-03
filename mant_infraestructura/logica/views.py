import inspect
from datetime import date
from django.shortcuts import render, redirect
from core.decorators import rol_requerido
from core.views import panel_depto
from core.departamentos import DEPARTAMENTOS
from .datos_simulados import (
    CATALOGO_MATERIALES,
    CATALOGO_MAQUINARIA,
    CATALOGO_COMBUSTIBLES,
    inicializar_sesion_infra,
    obtener_catalogo_por_tipo,
)
from .mensajeria_json import (
    DESTINOS_REPORTE,
    enviar_reporte_json,
    obtener_bandeja_infra,
    marcar_mensaje_completado,
    eliminar_mensaje_json,
)


def _procesar_accion_bandeja(request):
    """Atiende las acciones de 'Completado' y 'Eliminar' de la Bandeja desde cualquier vista."""
    if request.method != "POST":
        return False

    accion = request.POST.get("accion")
    if accion == "completar_mensaje":
        msg_uid = request.POST.get("msg_uid", "").strip()
        marcar_mensaje_completado(request.session, msg_uid)
        request.session["infra_flash"] = "Mensaje marcado como completado y archivado de la bandeja."
        return True

    if accion == "eliminar_mensaje":
        msg_uid = request.POST.get("msg_uid", "").strip()
        eliminar_mensaje_json(request.session, msg_uid)
        request.session["infra_flash"] = "Mensaje eliminado definitivamente de la bandeja."
        return True

    return False


def _render_infra(request, template_name, extra_context=None):
    pendientes, completados = obtener_bandeja_infra(request.session)
    contexto = {
        "seccion_activa": "",
        "mensaje_flash": request.session.pop("infra_flash", None),
        "bandeja_pendientes": pendientes,
        "bandeja_completados": completados,
    }
    if extra_context:
        contexto.update(extra_context)

    try:
        params = inspect.signature(panel_depto).parameters
        if len(params) >= 4:
            return panel_depto(request, "infra", template_name, contexto)
    except Exception:
        pass

    contexto.setdefault("mensajes", pendientes)
    contexto.setdefault("departamentos", DEPARTAMENTOS)
    return render(request, template_name, contexto)


@rol_requerido("infra")
def panel(request):
    inicializar_sesion_infra(request.session)
    if _procesar_accion_bandeja(request):
        return redirect("/infraestructura/")

    if request.method == "POST" and request.POST.get("accion") == "reset_demo":
        for clave in [
            "infra_personal",
            "infra_horarios",
            "infra_costos",
            "infra_carrito_costo",
            "infra_reportes",
        ]:
            request.session.pop(clave, None)
        inicializar_sesion_infra(request.session)
        request.session["infra_flash"] = "Datos simulados restaurados a su estado inicial."
        return redirect("/infraestructura/")

    horarios = request.session["infra_horarios"]
    costos = request.session["infra_costos"]
    reportes = request.session["infra_reportes"]
    personal = request.session["infra_personal"]

    programados = sum(1 for h in horarios if h["estado"] == "Programado")
    en_curso = sum(1 for h in horarios if h["estado"] == "En curso")
    costo_total = sum(c["total"] for c in costos)
    personal_activo = sum(1 for p in personal if p["estado"] != "Descanso")

    return _render_infra(
        request,
        "mant_infraestructura/vista/panel.html",
        {
            "seccion_activa": "panel",
            "kpi_programados": programados,
            "kpi_en_curso": en_curso,
            "kpi_costo_total": round(costo_total, 2),
            "kpi_reportes": len(reportes),
            "kpi_personal": personal_activo,
            "proximos_horarios": horarios[:4],
            "ultimos_reportes": reportes[:3],
        },
    )


@rol_requerido("infra")
def horarios(request):
    inicializar_sesion_infra(request.session)
    if _procesar_accion_bandeja(request):
        return redirect("/infraestructura/horarios/")

    lista_horarios = request.session["infra_horarios"]
    lista_personal = request.session["infra_personal"]

    if request.method == "POST":
        accion = request.POST.get("accion")

        if accion == "crear_horario":
            nuevo_folio = f"MNT-2026-{101 + len(lista_horarios)}"
            nuevo = {
                "folio": nuevo_folio,
                "instalacion": request.POST.get("instalacion", "").strip() or "Tramo sin especificar",
                "categoria": request.POST.get("categoria", "Vías y Aparatos de Vía"),
                "tipo": request.POST.get("tipo", "Preventivo"),
                "fecha": request.POST.get("fecha") or str(date.today()),
                "hora_inicio": request.POST.get("hora_inicio") or "00:30",
                "hora_fin": request.POST.get("hora_fin") or "04:00",
                "ventana": request.POST.get("ventana", "Nocturna (Corte de tracción)"),
                "responsable": request.POST.get("responsable", "Ing. Diego Alberto Tovar Jácome"),
                "estado": "Programado",
            }
            lista_horarios.insert(0, nuevo)
            request.session["infra_horarios"] = lista_horarios
            request.session["infra_flash"] = f"Orden {nuevo_folio} programada correctamente."
            return redirect("/infraestructura/horarios/")

        elif accion == "cambiar_estado":
            folio = request.POST.get("folio")
            nuevo_estado = request.POST.get("nuevo_estado")
            for h in lista_horarios:
                if h["folio"] == folio and nuevo_estado in ["Programado", "En curso", "Completado"]:
                    h["estado"] = nuevo_estado
                    break
            request.session["infra_horarios"] = lista_horarios
            request.session["infra_flash"] = f"Estado de {folio} actualizado a '{nuevo_estado}'."
            return redirect("/infraestructura/horarios/")

    filtro_estado = request.GET.get("estado", "Todos")
    if filtro_estado != "Todos":
        horarios_filtrados = [h for h in lista_horarios if h["estado"] == filtro_estado]
    else:
        horarios_filtrados = lista_horarios

    return _render_infra(
        request,
        "mant_infraestructura/vista/horarios.html",
        {
            "seccion_activa": "horarios",
            "horarios": horarios_filtrados,
            "filtro_estado": filtro_estado,
            "personal": lista_personal,
        },
    )


@rol_requerido("infra")
def costos(request):
    inicializar_sesion_infra(request.session)
    if _procesar_accion_bandeja(request):
        return redirect("/infraestructura/costos/")

    carrito = request.session["infra_carrito_costo"]
    historial_costos = request.session["infra_costos"]
    lista_horarios = request.session["infra_horarios"]

    if request.method == "POST":
        accion = request.POST.get("accion")

        if accion == "agregar_item":
            tipo = request.POST.get("tipo_recurso", "Material")
            item_id = request.POST.get("item_id", "")
            try:
                cantidad = float(request.POST.get("cantidad", 1))
                if cantidad <= 0:
                    cantidad = 1
            except ValueError:
                cantidad = 1

            catalogo = obtener_catalogo_por_tipo(tipo)
            seleccionado = next((x for x in catalogo if x["id"] == item_id), None)

            if seleccionado:
                subtotal = round(seleccionado["precio"] * cantidad, 2)
                carrito.append(
                    {
                        "tipo": tipo,
                        "nombre": seleccionado["nombre"],
                        "unidad": seleccionado["unidad"],
                        "cantidad": int(cantidad) if cantidad.is_integer() else cantidad,
                        "precio_unit": seleccionado["precio"],
                        "subtotal": subtotal,
                    }
                )
                request.session["infra_carrito_costo"] = carrito
                request.session["infra_flash"] = f"Agregado: {seleccionado['nombre']}."
            return redirect("/infraestructura/costos/")

        elif accion == "quitar_item":
            try:
                idx = int(request.POST.get("indice", -1))
                if 0 <= idx < len(carrito):
                    carrito.pop(idx)
                    request.session["infra_carrito_costo"] = carrito
            except ValueError:
                pass
            return redirect("/infraestructura/costos/")

        elif accion == "vaciar_carrito":
            request.session["infra_carrito_costo"] = []
            return redirect("/infraestructura/costos/")

        elif accion == "guardar_cotizacion":
            if carrito:
                orden = request.POST.get("orden_asociada", "").strip() or "Mantenimiento General de Vía"
                sub = round(sum(i["subtotal"] for i in carrito), 2)
                iva = round(sub * 0.16, 2)
                tot = round(sub + iva, 2)
                folio_c = f"COT-INF-{len(historial_costos) + 1:03d}"
                historial_costos.insert(
                    0,
                    {
                        "folio_costo": folio_c,
                        "orden": orden,
                        "fecha": str(date.today()),
                        "items": list(carrito),
                        "subtotal": sub,
                        "iva": iva,
                        "total": tot,
                    },
                )
                request.session["infra_costos"] = historial_costos
                request.session["infra_carrito_costo"] = []
                request.session["infra_flash"] = (
                    f"Presupuesto {folio_c} guardado (${tot:,.2f} MXN). Ya aparece cargado en Reportes."
                )
            return redirect("/infraestructura/costos/")

    subtotal_actual = round(sum(i["subtotal"] for i in carrito), 2)
    iva_actual = round(subtotal_actual * 0.16, 2)
    total_actual = round(subtotal_actual + iva_actual, 2)
    gran_total_historico = round(sum(c["total"] for c in historial_costos), 2)

    return _render_infra(
        request,
        "mant_infraestructura/vista/costos.html",
        {
            "seccion_activa": "costos",
            "catalogo_materiales": CATALOGO_MATERIALES,
            "catalogo_maquinaria": CATALOGO_MAQUINARIA,
            "catalogo_combustibles": CATALOGO_COMBUSTIBLES,
            "carrito": carrito,
            "subtotal_actual": subtotal_actual,
            "iva_actual": iva_actual,
            "total_actual": total_actual,
            "historial_costos": historial_costos,
            "gran_total_historico": gran_total_historico,
            "horarios": lista_horarios,
        },
    )


@rol_requerido("infra")
def reportes(request):
    inicializar_sesion_infra(request.session)
    if _procesar_accion_bandeja(request):
        return redirect("/infraestructura/reportes/")

    lista_reportes = request.session["infra_reportes"]
    lista_personal = request.session["infra_personal"]
    historial_costos = request.session["infra_costos"]
    carrito_costo = request.session.get("infra_carrito_costo", [])
    lista_horarios = request.session["infra_horarios"]

    if request.method == "POST":
        accion = request.POST.get("accion")

        if accion == "crear_reporte":
            folio = f"REP-INF-{len(lista_reportes) + 1:03d}"
            try:
                costo_val = float(request.POST.get("costo_reportado", 0) or 0)
            except ValueError:
                costo_val = 0.0

            pedidos = request.POST.getlist("pedido_item[]")
            ocupados = request.POST.getlist("ocupado_item[]")
            comparativa = []
            for p_txt, o_txt in zip(pedidos, ocupados):
                p_clean = p_txt.strip()
                o_clean = o_txt.strip()
                if p_clean or o_clean:
                    if not o_clean:
                        o_final = "Se ocupó: Sin consumo reportado"
                    elif o_clean.lower().startswith("se ocupó"):
                        o_final = o_clean
                    else:
                        o_final = f"Se ocupó: {o_clean}"
                    comparativa.append(
                        {
                            "pedido": p_clean or "Insumo de orden",
                            "ocupado": o_final,
                        }
                    )

            destino_codigo = request.POST.get("destino_envio", "ingenieria")
            nuevo_rep = {
                "folio": folio,
                "fecha": request.POST.get("fecha") or str(date.today()),
                "horario": request.POST.get("horario", "").strip() or "00:15 - 04:15 hrs",
                "instalacion": request.POST.get("instalacion", "").strip() or "Línea registrada",
                "acciones": request.POST.get("acciones", "").strip() or "Inspección y ajuste general de vía.",
                "comparativa": comparativa,
                "personal_cargo": request.POST.get("personal_cargo", "").strip() or "Ing. Diego Alberto Tovar Jácome",
                "costo_reportado": round(costo_val, 2),
                "resultado": request.POST.get("resultado", "Liberado para operación normal"),
                "enviado_a": "",
            }

            enviado_nombre = enviar_reporte_json(nuevo_rep, destino_codigo)
            if enviado_nombre:
                nuevo_rep["enviado_a"] = enviado_nombre
                msg = f"Reporte {folio} guardado y enviado por JSON a: {enviado_nombre}."
            else:
                msg = f"Reporte {folio} guardado en bitácora."

            lista_reportes.insert(0, nuevo_rep)
            request.session["infra_reportes"] = lista_reportes
            request.session["infra_flash"] = msg
            return redirect("/infraestructura/reportes/")

        elif accion == "reenviar_reporte":
            folio = request.POST.get("folio", "")
            destino_codigo = request.POST.get("destino_reenvio", "ingenieria")
            rep = next((r for r in lista_reportes if r["folio"] == folio), None)
            if rep:
                enviado_nombre = enviar_reporte_json(rep, destino_codigo)
                if enviado_nombre:
                    rep["enviado_a"] = enviado_nombre
                    request.session["infra_reportes"] = lista_reportes
                    request.session["infra_flash"] = f"Reporte {folio} enviado por JSON a {enviado_nombre}."
            return redirect("/infraestructura/reportes/")

    return _render_infra(
        request,
        "mant_infraestructura/vista/reportes.html",
        {
            "seccion_activa": "reportes",
            "reportes": lista_reportes,
            "personal": lista_personal,
            "historial_costos": historial_costos,
            "carrito_costo": carrito_costo,
            "horarios": lista_horarios,
            "destinos_reporte": DESTINOS_REPORTE,
        },
    )


@rol_requerido("infra")
def personal(request):
    inicializar_sesion_infra(request.session)
    if _procesar_accion_bandeja(request):
        return redirect("/infraestructura/personal/")

    lista_personal = request.session["infra_personal"]

    if request.method == "POST":
        accion = request.POST.get("accion")

        if accion == "agregar_personal":
            nuevo_id = f"PER-{len(lista_personal) + 1:02d}"
            nuevo = {
                "id": nuevo_id,
                "nombre": request.POST.get("nombre", "").strip() or "Técnico Nuevo",
                "puesto": request.POST.get("puesto", "").strip() or "Técnico de Vía",
                "cuadrilla": request.POST.get("cuadrilla", "Cuadrilla Alfa - Vías"),
                "turno": request.POST.get("turno", "Nocturno (23:30 - 04:30)"),
                "certificacion": request.POST.get("certificacion", "").strip() or "Seguridad Básica en Vía",
                "estado": "Disponible",
            }
            lista_personal.append(nuevo)
            request.session["infra_personal"] = lista_personal
            request.session["infra_flash"] = f"{nuevo['nombre']} agregado al padrón."
            return redirect("/infraestructura/personal/")

        elif accion == "cambiar_estado_personal":
            per_id = request.POST.get("per_id")
            nuevo_estado = request.POST.get("nuevo_estado")
            for p in lista_personal:
                if p["id"] == per_id and nuevo_estado in ["Disponible", "En campo", "Guardia nocturna", "Descanso"]:
                    p["estado"] = nuevo_estado
                    break
            request.session["infra_personal"] = lista_personal
            request.session["infra_flash"] = f"Disponibilidad actualizada para {per_id}."
            return redirect("/infraestructura/personal/")

    return _render_infra(
        request,
        "mant_infraestructura/vista/personal.html",
        {
            "seccion_activa": "personal",
            "personal": lista_personal,
        },
    )
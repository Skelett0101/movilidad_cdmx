"""LÓGICA de Tráfico y control: integra panel_depto de core con los módulos
de tráfico, tarjetas y notificaciones sin modificar la base de datos."""
import json
from decimal import InvalidOperation
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.views.decorators.http import require_POST

from core.decorators import rol_requerido
from core.views import panel_depto

from .modulo_notificaciones import notificar_departamento
from .modulo_tarjetas import obtener_tarjetas, recargar_tarjeta, transferir_saldo
from .modulo_trafico import (
    SISTEMAS,
    TIPOS_INCIDENCIA,
    agregar_parada,
    cargar_estado,
    consultar_ruta_optima,
    restablecer_todo,
    restablecer_tramo,
    simular_bloqueo_tramo,
)
from .recargas import contexto_recargas  # NUEVO: datos de la sección Tarjetas (recargas)


def _leer_notificaciones_depto(depto="trafico"):
    """Lee las notificaciones del buzón JSON de `depto` de forma segura."""
    try:
        from core import notificaciones as core_notif  # type: ignore

        if hasattr(core_notif, "leer"):
            return core_notif.leer(depto)
    except Exception:
        pass

    carpeta = Path(settings.BASE_DIR) / "notificaciones" / depto
    if not carpeta.exists():
        return []
    mensajes = []
    for archivo in sorted(carpeta.glob("*.json"), reverse=True):
        try:
            m = json.loads(archivo.read_text(encoding="utf-8"))
            m.setdefault("archivo", archivo.name)
            m.setdefault("leida", False)
            mensajes.append(m)
        except Exception:
            continue
    return mensajes


def _marcar_notificacion_leida(depto, archivo):
    """Marca como leída una notificación JSON del buzón de `depto`."""
    try:
        from core import notificaciones as core_notif  # type: ignore

        if hasattr(core_notif, "marcar_leida"):
            core_notif.marcar_leida(depto, archivo)
            return
    except Exception:
        pass

    ruta = Path(settings.BASE_DIR) / "notificaciones" / depto / Path(archivo).name
    if ruta.exists():
        m = json.loads(ruta.read_text(encoding="utf-8"))
        m["leida"] = True
        ruta.write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")


def _construir_extra(request):
    estado = cargar_estado()
    sistema_sel = request.GET.get("sistema", "ALL").upper()
    if sistema_sel not in {c for c, _, _ in SISTEMAS}:
        sistema_sel = "ALL"

    orden = {c: i for i, (c, _, _) in enumerate(SISTEMAS)}
    todos_tramos = []
    for t in sorted(estado.get("tramos", []), key=lambda x: (orden.get(x.get("medio"), 99), x.get("id", 0))):
        item = dict(t)
        item.setdefault("linea", item.get("linea_o_ruta", ""))
        item.setdefault("corredor", item.get("estacion_o_tramo", ""))
        todos_tramos.append(item)

    incidencias = [inc for inc in estado.get("incidencias", []) if inc.get("activa")]
    tarjetas = obtener_tarjetas()
    notificaciones_depto = _leer_notificaciones_depto("trafico")
    sin_leer = sum(1 for n in notificaciones_depto if not n.get("leida"))

    conteo = {c: 0 for c, _, _ in SISTEMAS}
    total_estaciones = 0
    for t in todos_tramos:
        conteo[t["medio"]] = conteo.get(t["medio"], 0) + 1
        total_estaciones += len(t.get("paradas", []))

    datos_json = {
        "sistemas": [{"code": c, "label": l, "color": col} for c, l, col in SISTEMAS],
        "sistema_inicial": sistema_sel,
        "tramos": todos_tramos,
    }

    return {
        "sistema_sel": sistema_sel,
        "sistemas": [{"code": c, "label": l, "color": col, "n": conteo[c]} for c, l, col in SISTEMAS],
        "todos_tramos": todos_tramos,
        "incidencias": incidencias,
        "tarjetas": tarjetas,
        "notificaciones_depto": notificaciones_depto,
        "sin_leer": sin_leer,
        "tipos_incidencia": TIPOS_INCIDENCIA,
        "datos": datos_json,
        "total_estaciones": total_estaciones,
        "tramos_operativos": sum(1 for t in todos_tramos if t.get("estado") == "OPERATIVA"),
    }


@rol_requerido("trafico")
def panel(request):
    if request.method == "POST" and request.POST.get("accion") not in ("enviar", "leida"):
        accion = request.POST.get("accion", "")
        sistema_actual = request.POST.get("sistema_actual", "ALL")
        try:
            if accion == "agregar_parada":
                tramo_id = request.POST.get("tramo_id")
                nombre = request.POST.get("nombre", "").strip()
                orden_parada = int(request.POST.get("orden", "1") or "1")
                lat = float(request.POST.get("latitud", "19.4326") or "19.4326")
                lon = float(request.POST.get("longitud", "-99.1332") or "-99.1332")
                if tramo_id and nombre:
                    tramo, _ = agregar_parada(tramo_id, nombre, orden_parada, lat, lon)
                    messages.success(request, f"Parada/estación '{nombre}' agregada a {tramo['linea_o_ruta']}.")
            elif accion == "crear_incidencia":
                tramo_id = request.POST.get("tramo_id")
                tipo = request.POST.get("tipo", "BLOQUEO")
                descripcion = request.POST.get("descripcion", "")
                ruta_alterna = request.POST.get("ruta_alterna", "")
                destino_notif = request.POST.get("notificar_depto", "")
                if tramo_id:
                    inc = simular_bloqueo_tramo(
                        tramo_id=int(tramo_id),
                        tipo=tipo,
                        descripcion=descripcion,
                        ruta_alterna=ruta_alterna,
                        origen="PANEL_WEB",
                    )
                    if destino_notif:
                        detalle_notif = (descripcion or "").strip() or inc["descripcion"]
                        notificar_departamento(
                            destino_notif,
                            f"Incidencia en {inc['tramo_texto']}",
                            {"detalle": detalle_notif},
                        )
                    messages.warning(request, f"Incidencia activa en {inc['tramo_texto']}. Ruta alterna: {inc['ruta_alterna']}")
            elif accion == "restablecer_tramo":
                tramo_id = request.POST.get("tramo_id")
                if tramo_id:
                    tramo = restablecer_tramo(int(tramo_id))
                    messages.success(request, f"Operación normal restablecida en {tramo['linea_o_ruta']}.")
            elif accion == "recargar_tarjeta":
                res = recargar_tarjeta(
                    tarjeta_id=request.POST.get("tarjeta_id"),
                    monto_raw=request.POST.get("monto", "0"),
                    canal=request.POST.get("canal", "APP_DIGITAL"),
                )
                messages.success(
                    request,
                    f"Recarga exitosa ({res['canal']}) en tarjeta {res['folio']}. Nuevo saldo: ${res['saldo_actual']:.2f}",
                )
            elif accion == "transferir_saldo":
                monto, folio_or, folio_dst = transferir_saldo(
                    origen_id=request.POST.get("origen_id"),
                    destino_id=request.POST.get("destino_id"),
                )
                messages.success(request, f"Se transfirieron ${monto:.2f} de la tarjeta {folio_or} a {folio_dst}.")
            elif accion == "marcar_leida":
                archivo = request.POST.get("archivo", "").strip()
                if archivo:
                    _marcar_notificacion_leida("trafico", archivo)
                    messages.success(request, "Notificación marcada como leída.")
        except (InvalidOperation, ValueError) as exc:
            messages.error(request, str(exc))
        url_panel = reverse("trafico_control:panel")
        return redirect(f"{url_panel}?sistema={sistema_actual}")

    # NUEVO: se mezclan los datos de recargas con los que ya enviabas al template
    extra = _construir_extra(request)
    extra.update(contexto_recargas(request))
    return panel_depto(request, "trafico", "trafico_control/vista/panel.html", extra)


@rol_requerido("trafico")
def api_ruta_optima(request):
    try:
        origen_id = int(request.GET.get("origen_id", "0"))
        destino_id = int(request.GET.get("destino_id", "0"))
        cerradas = [int(x) for x in request.GET.get("cerradas", "").split(",") if x.strip().isdigit()]
        forzado = request.GET.get("origen_forzado") == "1"
        resultado = consultar_ruta_optima(origen_id, destino_id, cerradas, origen_forzado=forzado)
        return JsonResponse(resultado, status=200 if resultado.get("ok") else 400)
    except Exception as exc:
        return JsonResponse({"ok": False, "error": str(exc)}, status=400)


@rol_requerido("trafico")
@require_POST
def api_restablecer_todo(request):
    ids = restablecer_todo()
    return JsonResponse({"ok": True, "tramos_restablecidos": ids})


@rol_requerido("trafico")
@require_POST
def api_toggle_tramo(request):
    try:
        data = json.loads(request.body.decode("utf-8"))
        tramo_id = int(data["tramo_id"])
        accion = data.get("accion", "cerrar")
        if accion == "restablecer":
            tramo = restablecer_tramo(tramo_id)
            return JsonResponse({"ok": True, "tramo_id": tramo["id"], "estado": tramo["estado"], "linea": tramo["linea_o_ruta"]})
        inc = simular_bloqueo_tramo(
            tramo_id=tramo_id,
            tipo=data.get("tipo", "BLOQUEO"),
            descripcion=data.get("descripcion", "Cierre en tiempo real durante simulación de ruta."),
            origen="SIMULADOR_TIEMPO_REAL",
        )
        return JsonResponse(
            {
                "ok": True,
                "tramo_id": inc["tramo_id"],
                "estado": "MANTENIMIENTO" if inc["tipo"] == "MANTENIMIENTO" else "BLOQUEADA",
                "linea": inc["tramo_texto"],
                "ruta_alterna": inc["ruta_alterna"],
            }
        )
    except Exception as exc:
        return JsonResponse({"ok": False, "error": str(exc)}, status=400)


@rol_requerido("trafico")
def api_estado_red(request):
    estado = cargar_estado()
    activas = [i for i in estado.get("incidencias", []) if i.get("activa")]
    return JsonResponse({"departamento": "trafico_y_control", "tramos": estado["tramos"], "incidencias_activas": activas})


@rol_requerido("trafico")
@require_POST
def api_yolo_alerta(request):
    try:
        data = json.loads(request.body.decode("utf-8"))
        tramo_id = int(data["tramo_id"])
        confianza = float(data.get("confianza", 0.0))
        objeto = data.get("objeto_detectado", "anomalia_vial")
        desc = data.get("descripcion", f"YOLOv8 detectó '{objeto}' con confianza {confianza:.2f}.")
        inc = simular_bloqueo_tramo(tramo_id=tramo_id, tipo="CONGESTION_IA", descripcion=desc, origen="YOLOv8")
        if data.get("notificar_depto"):
            notificar_departamento(data["notificar_depto"], f"Alerta YOLOv8: {inc['tramo_texto']}", {"ruta_alterna": inc["ruta_alterna"]})
        return JsonResponse(
            {"status": "alerta_registrada", "incidencia_id": inc["id"], "tramo": inc["tramo_texto"], "ruta_alterna": inc["ruta_alterna"]},
            status=201,
        )
    except Exception as exc:
        return JsonResponse({"status": "error", "detalle": str(exc)}, status=400)
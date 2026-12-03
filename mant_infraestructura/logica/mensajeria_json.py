import hashlib
import inspect
import json
from pathlib import Path
from django.conf import settings
from core.notificaciones import enviar, leer
from core.departamentos import DEPARTAMENTOS

DESTINOS_REPORTE = {
    "ingenieria": "Ingeniería y nuevos proyectos",
    "trafico": "Tráfico y control",
    "flota": "Mantenimiento de flota",
    "operativo": "Personal operativo de ruta",
    "seguridad": "Seguridad y jurídico",
    "atencion": "Atención al usuario",
    "rh": "Recursos humanos",
}


def _resolver_nombre_depto(codigo):
    if not codigo:
        return "Departamento externo"
    if codigo in DESTINOS_REPORTE:
        return DESTINOS_REPORTE[codigo]
    if isinstance(DEPARTAMENTOS, dict):
        val = DEPARTAMENTOS.get(codigo)
        if isinstance(val, dict):
            return val.get("nombre") or val.get("titulo") or codigo
        if isinstance(val, str):
            return val
    return str(codigo)


def _localizar_carpeta_infra():
    """Localiza la carpeta 'notificaciones/infra' donde core.notificaciones guarda cada JSON."""
    candidatos = []
    try:
        import core.notificaciones as mod_notif

        for attr in dir(mod_notif):
            val = getattr(mod_notif, attr)
            if isinstance(val, (str, Path)):
                p = Path(val)
                candidatos.append(p / "infra")
                candidatos.append(p)

        base_core = Path(inspect.getfile(mod_notif)).resolve().parent
        candidatos.extend([
            base_core / "notificaciones" / "infra",
            base_core.parent / "notificaciones" / "infra",
        ])
    except Exception:
        pass

    try:
        base_dir = Path(settings.BASE_DIR).resolve()
        candidatos.extend([
            base_dir / "notificaciones" / "infra",
            base_dir / "core" / "notificaciones" / "infra",
        ])
    except Exception:
        pass

    for carpeta in candidatos:
        try:
            if carpeta.exists() and carpeta.is_dir() and carpeta.name == "infra":
                return carpeta
        except Exception:
            continue
    return None


def _generar_uid(msg):
    """Obtiene el ID nativo del mensaje JSON o genera uno estable."""
    if isinstance(msg, dict) and msg.get("id"):
        return str(msg["id"])
    base = json.dumps(
        {
            "de": msg.get("de", ""),
            "para": msg.get("para", ""),
            "asunto": msg.get("asunto", ""),
            "fecha": str(msg.get("fecha", msg.get("timestamp", ""))),
            "datos": msg.get("datos", msg.get("detalle", "")),
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha1(base.encode("utf-8")).hexdigest()[:16]


def _formatear_valor(valor):
    """Formatea de manera legible textos, listas o diccionarios anidados."""
    if isinstance(valor, list):
        return ", ".join(_formatear_valor(x) for x in valor if x not in (None, ""))
    if isinstance(valor, dict):
        return " | ".join(
            f"{k}: {_formatear_valor(v)}"
            for k, v in valor.items()
            if v not in (None, "", [], {})
        )
    return str(valor)


def _extraer_contenido_mensaje(m):
    """Extrae el texto de 'datos.detalle' y cualquier campo adicional enviado en 'datos'."""
    datos = m.get("datos")
    lineas = []

    if isinstance(datos, dict):
        detalle_principal = (
            datos.get("detalle")
            or datos.get("mensaje")
            or datos.get("descripcion")
        )
        if detalle_principal:
            lineas.append(_formatear_valor(detalle_principal))

        for k, v in datos.items():
            if k not in ("detalle", "mensaje", "descripcion") and v not in (None, "", [], {}):
                etiqueta = str(k).replace("_", " ").capitalize()
                lineas.append(f"{etiqueta}: {_formatear_valor(v)}")
    elif isinstance(datos, str) and datos.strip():
        lineas.append(datos.strip())

    if not lineas and m.get("detalle"):
        lineas.append(_formatear_valor(m.get("detalle")))

    return "\n".join(lineas)


def enviar_reporte_json(reporte, destino_codigo):
    """Envía el reporte como diccionario estructurado JSON al buzón del departamento destino."""
    resumen_materiales = [
        f"{c['pedido']} -> {c['ocupado']}" for c in reporte.get("comparativa", [])
    ]
    datos_reporte = {
        "folio": reporte["folio"],
        "linea_instalacion": reporte["instalacion"],
        "fecha": str(reporte["fecha"]),
        "horario": reporte["horario"],
        "acciones_tomadas": reporte["acciones"],
        "materiales": (
            " | ".join(resumen_materiales)
            if resumen_materiales
            else "Sin insumos registrados"
        ),
        "personal_a_cargo": reporte["personal_cargo"],
        "costo_mxn": f"${reporte['costo_reportado']:,.2f}",
        "dictamen": reporte["resultado"],
    }
    asunto = f"Reporte {reporte['folio']} · {reporte['instalacion']}"

    if destino_codigo == "todos":
        for cod in ["ingenieria", "trafico"]:
            enviar("infra", cod, asunto, datos_reporte)
        return "Ingeniería y nuevos proyectos, Tráfico y control"

    if destino_codigo in DESTINOS_REPORTE:
        enviar("infra", destino_codigo, asunto, datos_reporte)
        return DESTINOS_REPORTE[destino_codigo]

    return None


def obtener_bandeja_infra(session):
    """
    Lee los mensajes dirigidos a 'infra', extrae su detalle desde 'datos'
    y los separa en 'pendientes' y 'completados'.
    """
    completados_ids = set(session.get("infra_mensajes_completados", []))
    eliminados_ids = set(session.get("infra_mensajes_eliminados", []))
    crudos = []

    try:
        leidos = leer("infra")
        if isinstance(leidos, list):
            crudos = leidos
    except Exception:
        crudos = []

    if not crudos:
        carpeta = _localizar_carpeta_infra()
        if carpeta:
            for archivo in sorted(carpeta.glob("*.json"), reverse=True):
                try:
                    data = json.loads(archivo.read_text(encoding="utf-8"))
                    if isinstance(data, dict):
                        crudos.append(data)
                except Exception:
                    continue

    pendientes = []
    completados = []

    for m in crudos:
        if not isinstance(m, dict):
            continue
        uid = _generar_uid(m)
        if uid in eliminados_ids or m.get("eliminado"):
            continue

        ya_completado = bool(m.get("completado")) or (uid in completados_ids)
        item = {
            "uid": uid,
            "de_codigo": m.get("de", ""),
            "de_nombre": _resolver_nombre_depto(m.get("de", "")),
            "asunto": m.get("asunto", "Sin asunto"),
            "detalle": _extraer_contenido_mensaje(m),
            "fecha": str(m.get("fecha") or m.get("timestamp") or ""),
            "completado": ya_completado,
        }
        if ya_completado:
            completados.append(item)
        else:
            pendientes.append(item)

    return pendientes, completados


def marcar_mensaje_completado(session, msg_uid):
    """Marca un mensaje como completado/leído en sesión y en su archivo .json de notificaciones/infra."""
    if not msg_uid:
        return

    completados_ids = list(session.get("infra_mensajes_completados", []))
    if msg_uid not in completados_ids:
        completados_ids.append(msg_uid)
        session["infra_mensajes_completados"] = completados_ids

    carpeta = _localizar_carpeta_infra()
    if not carpeta:
        return

    for archivo in carpeta.glob("*.json"):
        try:
            data = json.loads(archivo.read_text(encoding="utf-8"))
            if isinstance(data, dict) and _generar_uid(data) == msg_uid:
                data["completado"] = True
                data["leida"] = True
                archivo.write_text(
                    json.dumps(data, indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )
                break
        except Exception:
            continue


def eliminar_mensaje_json(session, msg_uid):
    """Elimina el archivo .json del mensaje en notificaciones/infra y lo quita de la sesión."""
    if not msg_uid:
        return

    eliminados_ids = list(session.get("infra_mensajes_eliminados", []))
    if msg_uid not in eliminados_ids:
        eliminados_ids.append(msg_uid)
        session["infra_mensajes_eliminados"] = eliminados_ids

    completados_ids = [
        uid for uid in session.get("infra_mensajes_completados", []) if uid != msg_uid
    ]
    session["infra_mensajes_completados"] = completados_ids

    carpeta = _localizar_carpeta_infra()
    if not carpeta:
        return

    for archivo in carpeta.glob("*.json"):
        try:
            data = json.loads(archivo.read_text(encoding="utf-8"))
            if isinstance(data, dict) and _generar_uid(data) == msg_uid:
                archivo.unlink()
                break
        except Exception:
            continue
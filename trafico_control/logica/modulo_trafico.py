import json
from pathlib import Path
from django.conf import settings

from .catalogo import construir as construir_catalogo, normalizar
from .ruteo import calcular_ruta

DATA_DIR = Path(settings.BASE_DIR) / "trafico_control" / "datos"
ESTADO_FILE = DATA_DIR / "estado_trafico.json"

SISTEMAS = [
    ("METRO", "Metro", "#EA580C"),
    ("MB", "Metrobús", "#DC2626"),
    ("CBB", "Cablebús", "#0284C7"),
    ("TL", "Tren Ligero", "#1D4ED8"),
    ("RTP", "RTP", "#0D9488"),
    ("ECOBICI", "Ecobici", "#E11D48"),
]

ESTADOS_LABEL = {
    "OPERATIVA": "Operativa",
    "BLOQUEADA": "Bloqueada",
    "MANTENIMIENTO": "Mantenimiento",
    "CERRADA": "Cerrada",
}

TIPOS_INCIDENCIA = [
    ("BLOQUEO", "Bloqueo vial / manifestación"),
    ("FALLA_ELECTRICA", "Falla eléctrica o señalización"),
    ("MANTENIMIENTO", "Mantenimiento programado"),
    ("CONGESTION_IA", "Congestión / incidente detectado por YOLOv8"),
]

RUTAS_ALTERNAS = {
    "METRO": "[Agente Tráfico] Habilitar servicio provisional RTP en paralelo y transbordo por líneas alternas del Metro/Metrobús.",
    "MB": "[Agente Tráfico] Desviar por carriles laterales / Ejes Viales y enlace con Metro o RTP.",
    "CBB": "[Agente Tráfico] Activar unidades alimentadoras RTP a nivel de calle.",
    "TL": "[Agente Tráfico] Enlace provisional RTP sobre Calzada de Tlalpan hacia Tasqueña / Xochimilco.",
    "RTP": "[Agente Tráfico] Reasignar unidades a otro corredor RTP o a Metrobús cercano.",
    "ECOBICI": "[Agente Tráfico] Redirigir a cicloestaciones adyacentes operando en el cuadrante.",
}

DATOS_INICIALES_TARJETAS = [
    {"id": 1, "folio": "MI-CDMX-001", "saldo": "145.50", "dias_inactividad": 12},
    {"id": 2, "folio": "MI-CDMX-002", "saldo": "68.00", "dias_inactividad": 340},
    {"id": 3, "folio": "MI-CDMX-003", "saldo": "210.00", "dias_inactividad": 5},
]

MEDIO_LABELS = {
    "METRO": "Metro",
    "MB": "Metrobús",
    "CBB": "Cablebús",
    "TL": "Tren Ligero",
    "RTP": "RTP",
    "ECOBICI": "Ecobici",
}


def _fmt_hhmm(tupla_hm):
    h, m = int(tupla_hm[0]), int(tupla_hm[1])
    return f"{h:02d}:{m:02d}"


def _tramos_desde_catalogo():
    tramos = []
    pid_counter = 1000
    for tid, item in enumerate(construir_catalogo(), start=1):
        medio = item["medio"]
        paradas_raw = item.get("paradas", [])
        paradas_list = []
        for orden, p in enumerate(paradas_raw, start=1):
            pid_counter += 1
            paradas_list.append([pid_counter, p[0], orden, float(p[1]), float(p[2])])

        mid_p = paradas_list[len(paradas_list) // 2] if paradas_list else [0, "", 1, 19.4326, -99.1332]
        tramos.append({
            "id": tid,
            "medio": medio,
            "medio_label": MEDIO_LABELS.get(medio, medio),
            "linea_o_ruta": item["linea"],
            "direccion": item.get("direccion", ""),
            "estacion_o_tramo": item.get("corredor", ""),
            "horario": f"{_fmt_hhmm(item['apertura'])} - {_fmt_hhmm(item['cierre'])}",
            "estado": "OPERATIVA",
            "estado_label": "Operativa",
            "latitud": mid_p[3],
            "longitud": mid_p[4],
            "color": item.get("color", "#0059A6"),
            "nota": item.get("nota", ""),
            "paradas": paradas_list,
        })
    return tramos


def _default_state():
    return {
        "tramos": _tramos_desde_catalogo(),
        "incidencias": [],
        "tarjetas": [dict(x) for x in DATOS_INICIALES_TARJETAS],
        "next_incidencia_id": 1,
        "next_parada_id": 90000,
    }


def cargar_estado():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not ESTADO_FILE.exists():
        estado = _default_state()
        guardar_estado(estado)
        return estado
    return json.loads(ESTADO_FILE.read_text(encoding="utf-8"))


def guardar_estado(estado):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ESTADO_FILE.write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")


def _buscar_tramo(estado, tramo_id):
    tid = int(tramo_id)
    for t in estado["tramos"]:
        if int(t["id"]) == tid:
            return t
    raise ValueError(f"Tramo {tid} no encontrado.")


def sugerir_alterna(estado, tramo):
    if tramo["medio"] == "ECOBICI":
        return RUTAS_ALTERNAS["ECOBICI"]

    nombres = {normalizar(p[1]): p[1] for p in tramo.get("paradas", [])}
    rtp, otras = [], []
    for otro in estado["tramos"]:
        if otro["id"] == tramo["id"] or otro["estado"] != "OPERATIVA" or otro["medio"] == "ECOBICI":
            continue
        comunes = [nombres[n] for n in {normalizar(p[1]) for p in otro.get("paradas", [])} if n in nombres]
        if len(comunes) < 2 and not (otro["medio"] != "RTP" and comunes):
            continue
        item = (len(comunes), otro, sorted(comunes)[:4])
        (rtp if otro["medio"] == "RTP" else otras).append(item)

    if not rtp and not otras:
        return RUTAS_ALTERNAS.get(tramo["medio"], "[Agente Tráfico] Reencaminar por corredor alterno disponible.")

    partes = []
    if rtp:
        rtp.sort(key=lambda x: -x[0])
        n, otro, comunes = rtp[0]
        partes.append(f"habilitar {otro['linea_o_ruta']} en paralelo (cubre {n} estaciones, p. ej. {', '.join(comunes)})")
    if otras:
        otras.sort(key=lambda x: (-x[0], x[1]["medio"]))
        enlaces = [f"{o['medio_label']} {o['linea_o_ruta'].split(' (')[0]}" for _, o, _ in otras[:3]]
        partes.append("transbordo por " + ", ".join(enlaces))
    texto = " y ".join(partes)
    return "[Agente Tráfico] " + texto[0].upper() + texto[1:] + "."


def simular_bloqueo_tramo(tramo_id, tipo="BLOQUEO", descripcion="", ruta_alterna="", origen="PANEL_WEB"):
    estado = cargar_estado()
    tramo = _buscar_tramo(estado, tramo_id)
    tramo["estado"] = "MANTENIMIENTO" if tipo == "MANTENIMIENTO" else "BLOQUEADA"
    tramo["estado_label"] = ESTADOS_LABEL[tramo["estado"]]

    alterna = (ruta_alterna or "").strip() or sugerir_alterna(estado, tramo)
    inc = {
        "id": estado["next_incidencia_id"],
        "tramo_id": tramo["id"],
        "tramo_texto": f"[{tramo['medio_label']}] {tramo['linea_o_ruta']} ({tramo['direccion']})",
        "tipo": tipo,
        "tipo_label": dict(TIPOS_INCIDENCIA).get(tipo, tipo),
        "descripcion": (descripcion or "").strip() or f"Evento {tipo} registrado en {tramo['linea_o_ruta']}.",
        "ruta_alterna": alterna,
        "origen": origen,
        "activa": True,
    }
    estado["next_incidencia_id"] += 1
    estado["incidencias"].append(inc)
    guardar_estado(estado)
    return inc


def restablecer_tramo(tramo_id):
    estado = cargar_estado()
    tramo = _buscar_tramo(estado, tramo_id)
    tramo["estado"] = "OPERATIVA"
    tramo["estado_label"] = ESTADOS_LABEL["OPERATIVA"]
    for inc in estado["incidencias"]:
        if int(inc["tramo_id"]) == int(tramo["id"]):
            inc["activa"] = False
    guardar_estado(estado)
    return tramo


def restablecer_todo():
    estado = cargar_estado()
    afectados = []
    for t in estado["tramos"]:
        if t["estado"] != "OPERATIVA":
            afectados.append(t["id"])
            t["estado"] = "OPERATIVA"
            t["estado_label"] = ESTADOS_LABEL["OPERATIVA"]
    for inc in estado["incidencias"]:
        inc["activa"] = False
    guardar_estado(estado)
    return afectados


def agregar_parada(tramo_id, nombre, orden=1, latitud=19.4326, longitud=-99.1332):
    estado = cargar_estado()
    tramo = _buscar_tramo(estado, tramo_id)
    nueva_id = estado["next_parada_id"]
    estado["next_parada_id"] += 1
    parada = [nueva_id, nombre.strip(), int(orden), float(latitud), float(longitud)]
    tramo.setdefault("paradas", []).append(parada)
    tramo["paradas"].sort(key=lambda p: (int(p[2]), int(p[0])))
    guardar_estado(estado)
    return tramo, parada


def consultar_ruta_optima(origen_id, destino_id, cerradas_ids=None, origen_forzado=False):
    estado = cargar_estado()
    cerradas_set = set(cerradas_ids or [])
    for t in estado["tramos"]:
        if t["estado"] != "OPERATIVA":
            cerradas_set.add(int(t["id"]))
    return calcular_ruta(origen_id, destino_id, list(cerradas_set), origen_forzado=origen_forzado, estado=estado)
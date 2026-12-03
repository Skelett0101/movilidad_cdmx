"""
Agente de ruteo: calcula la ruta más rápida entre dos estaciones de cualquier sistema.

Modelo: cada estación de cada línea es un nodo. Hay aristas
- "tramo":      entre estaciones consecutivas de una misma línea (se saltan las cerradas),
- "bici":       entre cicloestaciones de un mismo polígono Ecobici,
- "transbordo": caminata entre estaciones de líneas distintas (misma estación o a <= 450 m),
con costos en minutos (velocidad del sistema + tiempo en parada + espera al abordar).
"""
import heapq
import math

from .catalogo import normalizar

VELOCIDAD_KMH = {"METRO": 36.0, "MB": 20.0, "CBB": 18.0, "TL": 26.0, "RTP": 17.0, "ECOBICI": 13.0}
PARADA_MIN = {"METRO": 0.6, "MB": 0.5, "CBB": 0.8, "TL": 0.6, "RTP": 0.6, "ECOBICI": 0.0}
ESPERA_MIN = {"METRO": 3.0, "MB": 3.5, "CBB": 2.5, "TL": 5.0, "RTP": 6.0, "ECOBICI": 1.5}
FACTOR_RODEO = {"METRO": 1.05, "MB": 1.15, "CBB": 1.05, "TL": 1.05, "RTP": 1.2, "ECOBICI": 1.25}
CAMINATA_KMH = 4.8
RADIO_TRANSBORDO_KM = 0.45
RADIO_MISMO_NOMBRE_KM = 1.0
RADIO_BICI_KM = 3.5

_CACHE = {"firma": None}


def _obtener_estado(estado=None):
    if estado is not None:
        return estado
    from .modulo_trafico import cargar_estado
    return cargar_estado()


def distancia_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _estatico(estado):
    """Nodos y transbordos desde el estado JSON; se cachean mientras no cambien tramos/paradas."""
    tramos = estado.get("tramos", [])
    max_pid = max(
        (int(p[0]) for t in tramos for p in t.get("paradas", []) if len(p) >= 5),
        default=0,
    )
    total_paradas = sum(len(t.get("paradas", [])) for t in tramos)
    firma = (total_paradas, len(tramos), max_pid)
    if _CACHE["firma"] == firma and "nodos" in _CACHE:
        return _CACHE

    nodos = {}
    for t in tramos:
        tid = int(t["id"])
        medio_code = t.get("medio", "METRO")
        medio_label = t.get("medio_label", medio_code)
        linea = t.get("linea_o_ruta", "")
        color = t.get("color", "#0059A6")
        for p in t.get("paradas", []):
            pid, nombre, orden, lat, lon = int(p[0]), p[1], int(p[2]), float(p[3]), float(p[4])
            nodos[pid] = {
                "id": pid,
                "nombre": nombre,
                "norm": normalizar(nombre),
                "tramo_id": tid,
                "linea": linea,
                "medio": medio_label,
                "medio_code": medio_code,
                "color": color,
                "orden": orden,
                "lat": lat,
                "lon": lon,
            }

    celdas = {}
    for n in nodos.values():
        celdas.setdefault((int(n["lat"] // 0.01), int(n["lon"] // 0.01)), []).append(n)

    transbordos = {nid: [] for nid in nodos}
    for (ci, cj), lista in celdas.items():
        vecinos = [n for di in (-1, 0, 1) for dj in (-1, 0, 1) for n in celdas.get((ci + di, cj + dj), [])]
        for a in lista:
            for b in vecinos:
                if a["id"] == b["id"] or a["tramo_id"] == b["tramo_id"]:
                    continue
                d = distancia_km(a["lat"], a["lon"], b["lat"], b["lon"])
                if d <= RADIO_TRANSBORDO_KM or (a["norm"] == b["norm"] and d <= RADIO_MISMO_NOMBRE_KM):
                    minutos = d / CAMINATA_KMH * 60.0 + ESPERA_MIN.get(b["medio_code"], 3.0) + 1.0
                    transbordos[a["id"]].append((b["id"], round(minutos, 2), d))

    _CACHE.update(firma=firma, nodos=nodos, transbordos=transbordos)
    return _CACHE


def _costo_tramo(medio, dist_km):
    return dist_km * FACTOR_RODEO.get(medio, 1.1) / VELOCIDAD_KMH.get(medio, 20.0) * 60.0 + PARADA_MIN.get(medio, 0.5)


def calcular_ruta(origen_id, destino_id, estaciones_cerradas=(), origen_forzado=False, estado=None):
    estado_actual = _obtener_estado(estado)
    est = _estatico(estado_actual)
    nodos, transbordos = est["nodos"], est["transbordos"]
    cerradas = {int(x) for x in estaciones_cerradas}
    estado_tramo = {int(t["id"]): t.get("estado", "OPERATIVA") for t in estado_actual.get("tramos", [])}

    origen_id = int(origen_id)
    destino_id = int(destino_id)

    if origen_id not in nodos or destino_id not in nodos:
        return {"ok": False, "error": "Estación de origen o destino no encontrada."}
    if origen_id == destino_id:
        return {"ok": False, "error": "El origen y el destino son la misma estación."}

    def operativa(nid):
        n = nodos[nid]
        return estado_tramo.get(n["tramo_id"]) == "OPERATIVA" and nid not in cerradas

    if not operativa(destino_id):
        return {"ok": False, "error": f"El destino «{nodos[destino_id]['nombre']}» está cerrado o su línea está bloqueada."}
    if not origen_forzado and not operativa(origen_id):
        return {"ok": False, "error": f"El origen «{nodos[origen_id]['nombre']}» está cerrado o su línea está bloqueada."}

    activos = {nid for nid in nodos if operativa(nid)}
    activos.add(origen_id)

    grafo = {nid: [] for nid in activos}
    por_tramo = {}
    for nid in activos:
        por_tramo.setdefault(nodos[nid]["tramo_id"], []).append(nodos[nid])

    for tramo_id, lista in por_tramo.items():
        medio = lista[0]["medio_code"]
        if estado_tramo.get(tramo_id) != "OPERATIVA":
            continue
        lista.sort(key=lambda x: x["orden"])
        if medio == "ECOBICI":
            for i in range(len(lista)):
                for j in range(i + 1, len(lista)):
                    a, b = lista[i], lista[j]
                    d = distancia_km(a["lat"], a["lon"], b["lat"], b["lon"])
                    if d <= RADIO_BICI_KM:
                        c = _costo_tramo(medio, d) + 1.0
                        grafo[a["id"]].append((b["id"], c, "bici", d))
                        grafo[b["id"]].append((a["id"], c, "bici", d))
        else:
            for a, b in zip(lista, lista[1:]):
                d = distancia_km(a["lat"], a["lon"], b["lat"], b["lon"])
                c = _costo_tramo(medio, d)
                grafo[a["id"]].append((b["id"], c, "tramo", d))
                grafo[b["id"]].append((a["id"], c, "tramo", d))

    for a_id in activos:
        for b_id, c, d in transbordos[a_id]:
            if b_id in activos:
                grafo[a_id].append((b_id, c, "transbordo", d))

    dist = {nid: math.inf for nid in activos}
    previo = {}
    dist[origen_id] = 0.0
    cola = [(0.0, origen_id)]
    while cola:
        d_act, u = heapq.heappop(cola)
        if d_act > dist[u]:
            continue
        if u == destino_id:
            break
        for v, peso, tipo, km in grafo[u]:
            nd = d_act + peso
            if nd < dist[v]:
                dist[v] = nd
                previo[v] = (u, tipo, peso, km)
                heapq.heappush(cola, (nd, v))

    if dist.get(destino_id, math.inf) == math.inf:
        return {
            "ok": False,
            "error": "No hay ruta disponible con los cierres actuales. Prueba reabriendo estaciones o líneas, "
                     "o usa un corredor RTP como alterno.",
        }

    camino = [destino_id]
    while camino[-1] != origen_id:
        camino.append(previo[camino[-1]][0])
    camino.reverse()

    ruta, legs = [], []
    km_total = 0.0
    for i, nid in enumerate(camino):
        n = dict(nodos[nid])
        if i == 0:
            n.update(via="inicio", minutos=0.0, km=0.0)
        else:
            _, tipo, peso, km = previo[nid]
            n.update(via=tipo, minutos=round(peso, 2), km=round(km, 3))
            km_total += km
        ruta.append(n)

        if i == 0 or n["via"] == "transbordo" or n["tramo_id"] != ruta[i - 1]["tramo_id"]:
            if i > 0 and n["via"] == "transbordo":
                legs.append({
                    "tipo": "transbordo", "desde": ruta[i - 1]["nombre"], "hasta": n["nombre"],
                    "minutos": n["minutos"], "metros": int(n["km"] * 1000), "idx_inicio": i - 1, "idx_fin": i,
                    "a_medio": n["medio"], "a_linea": n["linea"], "a_color": n["color"],
                })
            legs.append({
                "tipo": "viaje", "medio": n["medio"], "medio_code": n["medio_code"], "linea": n["linea"],
                "color": n["color"], "tramo_id": n["tramo_id"], "desde": n["nombre"], "hasta": n["nombre"],
                "estaciones": 0, "minutos": 0.0, "km": 0.0, "idx_inicio": i, "idx_fin": i,
            })
        elif legs and legs[-1]["tipo"] == "viaje":
            g = legs[-1]
            g.update(hasta=n["nombre"], idx_fin=i, estaciones=g["estaciones"] + 1,
                     minutos=round(g["minutos"] + n["minutos"], 1), km=round(g["km"] + n["km"], 2))

    legs = [g for g in legs if not (g["tipo"] == "viaje" and g["estaciones"] == 0 and len(legs) > 1)]
    for g in legs:
        if g["tipo"] == "viaje":
            g["minutos"] = round(g["minutos"], 1)

    return {
        "ok": True,
        "tiempo_total_min": round(dist[destino_id], 1),
        "num_paradas": len(ruta),
        "num_transbordos": sum(1 for g in legs if g["tipo"] == "transbordo"),
        "distancia_km": round(km_total, 1),
        "ruta": ruta,
        "tramos": legs,
    }
from decimal import Decimal, ROUND_HALF_UP
from .modulo_trafico import cargar_estado, guardar_estado

DIAS_CADUCIDAD = 300


def _fmt_money(val):
    return f"{Decimal(val).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP):.2f}"


def obtener_tarjetas():
    estado = cargar_estado()
    modificado = False
    for t in estado.get("tarjetas", []):
        dias = int(t.get("dias_inactividad", 0))
        nuevo_estado = "CADUCADA" if dias > DIAS_CADUCIDAD else "ACTIVA"
        if t.get("estado") != nuevo_estado:
            t["estado"] = nuevo_estado
            modificado = True
        t["saldo_fmt"] = _fmt_money(t.get("saldo", "0.00"))
    if modificado:
        guardar_estado(estado)
    return estado.get("tarjetas", [])


def recargar_tarjeta(tarjeta_id, monto_raw, canal="APP_DIGITAL"):
    estado = cargar_estado()
    tarjeta = next((t for t in estado["tarjetas"] if int(t["id"]) == int(tarjeta_id)), None)
    if not tarjeta:
        raise ValueError("Tarjeta no encontrada.")

    dias = int(tarjeta.get("dias_inactividad", 0))
    if dias > DIAS_CADUCIDAD:
        raise ValueError("Tarjeta caducada (>300 días sin uso): transfiere su saldo a una tarjeta activa.")

    monto = Decimal(str(monto_raw)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if monto <= Decimal("0.00"):
        raise ValueError("El monto de recarga debe ser mayor a cero.")

    nuevo_saldo = (Decimal(str(tarjeta["saldo"])) + monto).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    tarjeta["saldo"] = f"{nuevo_saldo:.2f}"
    tarjeta["saldo_fmt"] = f"{nuevo_saldo:.2f}"
    tarjeta["dias_inactividad"] = 0
    tarjeta["estado"] = "ACTIVA"
    guardar_estado(estado)
    return {"canal": canal, "saldo_actual": nuevo_saldo, "folio": tarjeta["folio"]}


def transferir_saldo(origen_id, destino_id):
    estado = cargar_estado()
    origen = next((t for t in estado["tarjetas"] if int(t["id"]) == int(origen_id)), None)
    destino = next((t for t in estado["tarjetas"] if int(t["id"]) == int(destino_id)), None)
    if not origen or not destino:
        raise ValueError("Selecciona tarjeta origen y destino válidas.")
    if int(origen["id"]) == int(destino["id"]):
        raise ValueError("La tarjeta destino debe ser distinta.")
    if int(origen.get("dias_inactividad", 0)) <= DIAS_CADUCIDAD:
        raise ValueError("Solo se permite transferir saldo desde una tarjeta caducada (>300 días).")
    if int(destino.get("dias_inactividad", 0)) > DIAS_CADUCIDAD:
        raise ValueError("La tarjeta destino debe estar activa.")

    monto = Decimal(str(origen["saldo"])).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    nuevo_destino = (Decimal(str(destino["saldo"])) + monto).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    origen["saldo"] = "0.00"
    origen["saldo_fmt"] = "0.00"
    destino["saldo"] = f"{nuevo_destino:.2f}"
    destino["saldo_fmt"] = f"{nuevo_destino:.2f}"
    destino["dias_inactividad"] = 0
    destino["estado"] = "ACTIVA"
    guardar_estado(estado)
    return monto, origen["folio"], destino["folio"]
"""Recargas de la Tarjeta MI para el panel de Tráfico.

Versión autónoma: guarda saldo y movimientos en la SESIÓN del usuario, así funciona sin
tocar modelos. Cuando quieras usar tu base de datos, solo cambia _leer_estado() y
_guardar_recarga().
"""
import uuid

from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST

MAXIMO = 1000          # saldo máximo permitido en la tarjeta
MINIMO = 10            # recarga mínima
OPCIONES = [20, 50, 100, 200, 500]
MONTO_INICIAL = 50
SALDO_INICIAL = 120    # saldo con el que arranca la demo

TARJETA_BANCO = {
    "banco": "Banco Demo", "tipo": "Débito", "ultimos": "4821",
    "titular": "TITULAR DEMO", "vence": "09/28",
}

METODOS = [
    {"clave": "tarjeta", "nombre": "Tarjeta bancaria", "lema": "Al instante",
     "detalle": "Carga desde tu tarjeta guardada.",
     "nota": "Se cargará a tu tarjeta bancaria terminación 4821."},
    {"clave": "maquina", "nombre": "Máquina", "lema": "Autoservicio",
     "detalle": "Acerca tu tarjeta MI al lector.",
     "nota": "Acerca tu Tarjeta MI al lector de la máquina."},
    {"clave": "taquilla", "nombre": "Taquilla", "lema": "Con efectivo",
     "detalle": "Paga en efectivo con el cajero.",
     "nota": "Entrega el efectivo en la taquilla."},
]
TITULOS = {
    "tarjeta": "Recarga con tarjeta bancaria",
    "maquina": "Recarga en máquina",
    "taquilla": "Recarga en taquilla",
}


def _leer_estado(request):
    saldo = int(request.session.get("mi_saldo", SALDO_INICIAL))
    movs = list(request.session.get("mi_movs", []))
    return saldo, movs


def _guardar_recarga(request, metodo, monto):
    saldo, movs = _leer_estado(request)
    saldo += monto
    movs.insert(0, {
        "titulo": TITULOS[metodo],
        "detalle": timezone.localtime().strftime("%d/%m/%Y %H:%M"),
        "monto": str(monto),
    })
    request.session["mi_saldo"] = saldo
    request.session["mi_movs"] = movs[:10]
    return saldo, request.session["mi_movs"][0]


def _nuevo_token(request):
    token = uuid.uuid4().hex
    request.session["rc_token"] = token
    return token


def contexto_recargas(request):
    """Variables que usa la sección Tarjetas de panel.html. Mézclalas en el contexto de tu vista."""
    saldo, movs = _leer_estado(request)
    disponible = max(0, MAXIMO - saldo)
    if disponible >= MINIMO:
        monto_inicial = max(MINIMO, min(MONTO_INICIAL, disponible - disponible % 10))
    else:
        monto_inicial = MINIMO
    return {
        "saldo": saldo,
        "maximo": MAXIMO,
        "disponible": disponible,
        "porcentaje": round(saldo * 100 / MAXIMO),
        "monto_inicial": monto_inicial,
        "opciones": OPCIONES,
        "metodos": METODOS,
        "metodo_inicial": "tarjeta",
        "tarjeta_banco": TARJETA_BANCO,
        "movimientos": movs,
        "token": _nuevo_token(request),
        "error": "",
    }


@require_POST
def procesar_recarga(request):
    def fallo(msg, status=400):
        return JsonResponse({"ok": False, "error": msg, "token": _nuevo_token(request)}, status=status)

    if request.POST.get("token", "") != request.session.get("rc_token"):
        return fallo("La página expiró. Intenta de nuevo.", 409)

    metodo = request.POST.get("metodo", "")
    if metodo not in TITULOS:
        return fallo("Método de recarga no válido.")

    try:
        monto = int(request.POST.get("monto", ""))
    except ValueError:
        return fallo("Escribe un monto válido.")

    saldo, _ = _leer_estado(request)
    disponible = MAXIMO - saldo
    if monto < MINIMO:
        return fallo(f"El monto mínimo es ${MINIMO}.")
    if monto > disponible:
        return fallo(f"Solo puedes recargar hasta ${max(0, disponible)}.")

    nuevo_saldo, mov = _guardar_recarga(request, metodo, monto)
    return JsonResponse({
        "ok": True,
        "saldo": nuevo_saldo,
        "disponible": MAXIMO - nuevo_saldo,
        "porcentaje": round(nuevo_saldo * 100 / MAXIMO),
        "monto": monto,
        "mov": mov,
        "token": _nuevo_token(request),
    })

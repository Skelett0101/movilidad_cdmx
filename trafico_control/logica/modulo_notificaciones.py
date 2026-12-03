from core import notificaciones


def notificar_departamento(para, asunto, datos=None):
    return notificaciones.enviar("trafico", para, asunto, datos or {})


def listar_notificaciones_trafico():
    return notificaciones.leer("trafico")


def marcar_notificacion_leida(archivo):
    return notificaciones.marcar_leida("trafico", archivo)
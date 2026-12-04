from django.urls import path
from . import views
from .recargas import procesar_recarga

app_name = "trafico_control"

urlpatterns = [
    path("", views.panel, name="panel"),
    path("api/ruta-optima/", views.api_ruta_optima, name="api_ruta_optima"),
    path("api/restablecer-todo/", views.api_restablecer_todo, name="api_restablecer_todo"),
    path("api/tramo/toggle/", views.api_toggle_tramo, name="api_toggle_tramo"),
    path("api/estado-red/", views.api_estado_red, name="api_estado_red"),
    path("api/yolo-alerta/", views.api_yolo_alerta, name="api_yolo_alerta"),
<<<<<<< HEAD
    path("recargas/procesar/", procesar_recarga, name="procesar_recarga"),
=======
>>>>>>> origin/main
]
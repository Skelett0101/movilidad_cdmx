from django.urls import path

from . import views

app_name = "ingenieria_proyectos"

urlpatterns = [
    path("", views.panel, name="panel"),
    path("Mtto/", views.reporte_mantenimiento, name="ingenieria_mtto"),
    path("mantenimiento/", views.reporte_mantenimiento),
    path("rh/", views.reporte_rh, name="ingenieria_rh"),
    path("trafico/", views.reporte_trafico, name="ingenieria_trafico"),
    path("seguimiento/", views.seguimiento, name="ingenieria_seguimiento"),
]
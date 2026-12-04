from django.urls import path
from . import views

app_name = 'mant_infraestructura'

urlpatterns = [
    path("", views.panel, name="panel"),
    path("horarios/", views.horarios, name="horarios"),
    path("costos/", views.costos, name="costos"),
    path("reportes/", views.reportes, name="reportes"),
    path("personal/", views.personal, name="personal"),
] 
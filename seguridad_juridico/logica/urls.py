from django.urls import path

from . import views

app_name = 'seguridad_juridico'

urlpatterns = [
    path('', views.panel, name='panel'),
    # Agrega aquí las demás rutas de tu departamento.
]

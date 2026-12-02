from django.urls import path

from . import views

app_name = 'mant_infraestructura'

urlpatterns = [
    path('', views.panel, name='panel'),
    # Agrega aquí las demás rutas de tu departamento.
]

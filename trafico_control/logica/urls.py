from django.urls import path

from . import views

app_name = 'trafico_control'

urlpatterns = [
    path('', views.panel, name='panel'),
    # Agrega aquí las demás rutas de tu departamento.
]

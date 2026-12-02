from django.urls import path

from . import views

app_name = 'atencion_usuario'

urlpatterns = [
    path('', views.panel, name='panel'),
    # Agrega aquí las demás rutas de tu departamento.
]

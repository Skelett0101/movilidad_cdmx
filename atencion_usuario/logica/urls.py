from django.urls import path

from . import views

app_name = 'atencion_usuario'

urlpatterns = [
    path('', views.panel, name='panel'),
    path('reporte/', views.enviar_reporte, name='enviar_reporte'),
    # Agrega aquí las demás rutas de tu departamento.
]

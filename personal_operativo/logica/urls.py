from django.urls import path

from . import views

app_name = 'personal_operativo'

urlpatterns = [
    path('', views.panel, name='panel'),
    path('operadores/', views.operadores, name='operadores'),
    path('credencial/', views.credencial, name='credencial'),
    path('api/empleados-rh/', views.empleados_rh_api, name='empleados_rh_api'),
    path('agente/', views.agente_api, name='agente_api'),
]
from django.urls import path

from . import views

app_name = 'mant_flota'

urlpatterns = [
    path('', views.panel, name='panel'),
    path('ordenes/', views.ordenes, name='ordenes'),
    path('ordenes/<str:folio>/', views.orden, name='orden'),
    path('unidades/', views.unidades, name='unidades'),
    path('inventario/', views.inventario, name='inventario'),
    path('costos/', views.costos, name='costos'),
    path('reportes/', views.reportes, name='reportes'),
    path('reportes/entrega/<str:folio>/', views.entrega, name='entrega'),
]

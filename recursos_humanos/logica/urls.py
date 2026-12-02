from django.urls import path

from . import views

app_name = 'recursos_humanos'

urlpatterns = [
    path('', views.panel, name='panel'),
    path('contrataciones/', views.contrataciones, name='contrataciones'),
    path('pagos/', views.pagos, name='pagos'),
    path('nominas/', views.nominas, name='nominas'),
    path('evaluaciones/', views.evaluaciones, name='evaluaciones'),
    path('clima/', views.clima, name='clima'),
]

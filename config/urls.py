from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('core.urls')),
    path('trafico/', include('trafico_control.logica.urls')),
    path('operativo/', include('personal_operativo.logica.urls')),
    path('atencion/', include('atencion_usuario.logica.urls')),
    path('flota/', include('mant_flota.logica.urls')),
    path('infraestructura/', include('mant_infraestructura.logica.urls')),
    path('ingenieria/', include('ingenieria_proyectos.logica.urls')),
    path('rh/', include('recursos_humanos.logica.urls')),
    path('seguridad/', include('seguridad_juridico.logica.urls')),
]

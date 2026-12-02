from django.core.management.base import BaseCommand

from core.departamentos import DEPARTAMENTOS
from core.models import Usuario


class Command(BaseCommand):
    help = 'Crea el superusuario y un usuario de prueba por departamento.'

    def handle(self, *args, **opts):
        if not Usuario.objects.filter(username='admin').exists():
            Usuario.objects.create_superuser('admin', password='admin1234')
            self.stdout.write('admin / admin1234  (superusuario)')
        for rol, depto in DEPARTAMENTOS.items():
            u, nuevo = Usuario.objects.get_or_create(
                username=rol, defaults={'rol': rol, 'first_name': depto['nombre']})
            if nuevo:
                u.set_password('demo1234')
                u.save()
            self.stdout.write(f'{rol} / demo1234  -> {depto["nombre"]}')

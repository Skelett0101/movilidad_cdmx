from django.contrib.auth.models import AbstractUser
from django.db import models

from .departamentos import ROLES


class Usuario(AbstractUser):
    """Único modelo del proyecto: usuario con un rol (el departamento al que pertenece)."""
    rol = models.CharField(max_length=20, choices=ROLES, blank=True)

    class Meta:
        # La tabla ya existe en la BD (database/movilidad_db.sql): Django no la crea ni la migra.
        managed = False
        db_table = 'core_usuario'

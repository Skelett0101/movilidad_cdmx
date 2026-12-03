"""Tablas de Mantenimiento de flota.

Las tablas YA EXISTEN en la BD (vienen en database/movilidad_db.sql, sección
«Mantenimiento de flota»). Por eso managed = False: Django sólo las lee y
escribe, NUNCA las crea ni las migra.

El operador de la unidad y el responsable del trabajo son empleados de
rh_empleado, para que los datos coincidan con los de Recursos humanos.
"""
from django.db import models


class Unidad(models.Model):
    numero_economico = models.CharField(max_length=20, primary_key=True)
    tipo = models.CharField(max_length=20)
    linea = models.CharField(max_length=20, blank=True, default='')
    modelo = models.CharField(max_length=60, blank=True, default='')
    estatus = models.CharField(max_length=20, default='disponible')
    operador = models.ForeignKey(
        'recursos_humanos.Empleado', on_delete=models.SET_NULL, db_column='operador_id',
        null=True, blank=True, related_name='+',
    )
    kilometraje = models.PositiveIntegerField(default=0)

    class Meta:
        managed = False
        db_table = 'flota_unidad'
        ordering = ['numero_economico']
        verbose_name = 'unidad'
        verbose_name_plural = 'unidades'

    def __str__(self):
        return self.numero_economico


class Material(models.Model):
    clave = models.CharField(max_length=20, primary_key=True)
    nombre = models.CharField(max_length=80)
    unidad = models.CharField(max_length=12, default='pza')
    existencia = models.IntegerField(default=0)
    minimo = models.IntegerField(default=0)
    costo_unitario = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        managed = False
        db_table = 'flota_material'
        ordering = ['nombre']

    def __str__(self):
        return f'{self.clave} · {self.nombre}'


class Orden(models.Model):
    folio = models.CharField(max_length=20, primary_key=True)
    unidad = models.ForeignKey(
        Unidad, on_delete=models.DO_NOTHING, db_column='unidad', related_name='ordenes',
    )
    origen = models.CharField(max_length=40, blank=True, default='')
    origen_asunto = models.CharField(max_length=120, blank=True, default='')
    linea = models.CharField(max_length=20, blank=True, default='')
    estacion = models.CharField(max_length=60, blank=True, default='')
    falla = models.CharField(max_length=400, blank=True, default='')
    medio = models.CharField(max_length=20, blank=True, default='')
    importancia = models.CharField(max_length=20, blank=True, default='')
    tipo = models.CharField(max_length=20, blank=True, default='')
    estatus = models.CharField(max_length=20, default='recibido')
    responsable = models.ForeignKey(
        'recursos_humanos.Empleado', on_delete=models.SET_NULL, db_column='responsable_id',
        null=True, blank=True, related_name='+',
    )
    presupuesto = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    mano_obra = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    fecha_reporte = models.DateTimeField()
    fecha_compromiso = models.DateField(null=True, blank=True)
    fecha_entrega = models.DateField(null=True, blank=True)
    notas = models.CharField(max_length=800, blank=True, default='')
    usuario = models.CharField(max_length=150, blank=True, default='')

    class Meta:
        managed = False
        db_table = 'flota_orden'
        ordering = ['-fecha_reporte']

    def __str__(self):
        return f'{self.folio} · {self.unidad_id}'


class OrdenMaterial(models.Model):
    orden = models.ForeignKey(
        Orden, on_delete=models.CASCADE, db_column='folio', related_name='materiales',
    )
    clave = models.ForeignKey(
        Material, on_delete=models.DO_NOTHING, db_column='clave', related_name='+',
    )
    cantidad = models.PositiveIntegerField()
    costo_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    total = models.DecimalField(max_digits=12, decimal_places=2)
    fecha = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'flota_orden_material'
        ordering = ['id']

    def __str__(self):
        return f'{self.orden_id} · {self.clave_id} x{self.cantidad}'


class Movimiento(models.Model):
    tipo = models.CharField(max_length=10)  # entrada | salida
    clave = models.ForeignKey(
        Material, on_delete=models.DO_NOTHING, db_column='clave', related_name='movimientos',
    )
    cantidad = models.PositiveIntegerField()
    costo_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    folio = models.CharField(max_length=20, blank=True, default='')
    usuario = models.CharField(max_length=150, blank=True, default='')
    fecha = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'flota_movimiento'
        ordering = ['-fecha']

    def __str__(self):
        return f'{self.tipo} {self.cantidad} {self.clave_id}'


class Bitacora(models.Model):
    orden = models.ForeignKey(
        Orden, on_delete=models.CASCADE, db_column='folio', related_name='bitacora',
    )
    fecha = models.DateTimeField()
    usuario = models.CharField(max_length=150, blank=True, default='')
    estatus = models.CharField(max_length=20, blank=True, default='')
    nota = models.CharField(max_length=400, blank=True, default='')

    class Meta:
        managed = False
        db_table = 'flota_bitacora'
        ordering = ['fecha']

    def __str__(self):
        return f'{self.orden_id} · {self.estatus}'

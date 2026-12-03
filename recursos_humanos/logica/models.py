"""Tablas de Recursos Humanos.

Las tablas YA EXISTEN en la BD (vienen en database/movilidad_db.sql).
Por eso managed = False: Django solo las lee/escribe, NUNCA las crea ni las migra.
Si necesitas una columna nueva: agrégala en MySQL y luego aquí en el modelo.
"""
from django.db import models


class Empleado(models.Model):
    numero_empleado = models.CharField(max_length=10, unique=True)
    nombre = models.CharField(max_length=80)
    apellidos = models.CharField(max_length=120)
    puesto = models.CharField(max_length=100)
    area = models.CharField(max_length=60)
    fecha_ingreso = models.DateField()
    salario_mensual = models.DecimalField(max_digits=10, decimal_places=2)
    estatus = models.CharField(max_length=12, default='activo')

    class Meta:
        managed = False
        db_table = 'rh_empleado'
        ordering = ['numero_empleado']

    @property
    def nombre_completo(self):
        return f'{self.nombre} {self.apellidos}'

    def __str__(self):
        return f'{self.numero_empleado} · {self.nombre_completo}'


class Contratacion(models.Model):
    empleado = models.ForeignKey(Empleado, on_delete=models.DO_NOTHING, db_column='empleado_id')
    tipo_contrato = models.CharField(max_length=20)
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField(null=True, blank=True)
    puesto = models.CharField(max_length=100)
    salario_mensual = models.DecimalField(max_digits=10, decimal_places=2)
    estatus = models.CharField(max_length=12)
    observaciones = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        managed = False
        db_table = 'rh_contratacion'


class Pago(models.Model):
    empleado = models.ForeignKey(Empleado, on_delete=models.DO_NOTHING, db_column='empleado_id')
    concepto = models.CharField(max_length=80)
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    fecha_pago = models.DateField()
    metodo = models.CharField(max_length=20)

    class Meta:
        managed = False
        db_table = 'rh_pago'


class Nomina(models.Model):
    empleado = models.ForeignKey(Empleado, on_delete=models.DO_NOTHING, db_column='empleado_id')
    periodo_inicio = models.DateField()
    periodo_fin = models.DateField()
    sueldo_base = models.DecimalField(max_digits=10, decimal_places=2)
    percepciones = models.DecimalField(max_digits=10, decimal_places=2)
    deducciones = models.DecimalField(max_digits=10, decimal_places=2)
    neto = models.DecimalField(max_digits=10, decimal_places=2)
    fecha_pago = models.DateField()
    estatus = models.CharField(max_length=12)

    class Meta:
        managed = False
        db_table = 'rh_nomina'


class Evaluacion(models.Model):
    empleado = models.ForeignKey(Empleado, on_delete=models.DO_NOTHING, db_column='empleado_id')
    periodo = models.CharField(max_length=10)
    puntualidad = models.PositiveSmallIntegerField()
    calidad_trabajo = models.PositiveSmallIntegerField()
    trabajo_equipo = models.PositiveSmallIntegerField()
    calificacion_final = models.DecimalField(max_digits=4, decimal_places=2)
    evaluador = models.CharField(max_length=100)
    comentarios = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        managed = False
        db_table = 'rh_evaluacion'


class ClimaLaboral(models.Model):
    fecha = models.DateField()
    area = models.CharField(max_length=60)
    satisfaccion = models.PositiveSmallIntegerField()
    comunicacion = models.PositiveSmallIntegerField()
    ambiente = models.PositiveSmallIntegerField()
    comentario = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        managed = False
        db_table = 'rh_clima'

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (('Departamento', {'fields': ('rol',)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (('Departamento', {'fields': ('rol',)}),)
    list_display = ('username', 'rol', 'is_staff')

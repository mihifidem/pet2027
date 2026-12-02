from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class UsuarioAdmin(UserAdmin):
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Contacto", {"fields": ("email", "telefono", "fecha_nacimiento", "ciudad")}),
    )
    fieldsets = UserAdmin.fieldsets + (
        ("PET", {"fields": ("telefono", "fecha_nacimiento", "ciudad")}),
    )

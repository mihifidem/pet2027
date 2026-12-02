from django.contrib import admin

from .models import AlertaAnimal, BusquedaGuardada


@admin.register(BusquedaGuardada)
class BusquedaGuardadaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "usuario", "alertas_activas", "fecha_creacion")
    list_filter = ("alertas_activas",)
    search_fields = ("nombre", "usuario__username")


admin.site.register(AlertaAnimal)

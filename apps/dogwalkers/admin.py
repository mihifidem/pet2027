from django.contrib import admin

from .models import AnuncioPaseo, PerfilPaseador, SolicitudPresupuesto


admin.site.register(PerfilPaseador)
admin.site.register(AnuncioPaseo)


@admin.register(SolicitudPresupuesto)
class SolicitudPresupuestoAdmin(admin.ModelAdmin):
    list_display = ("anuncio", "cliente", "paseador", "estado", "creada_en")
    list_filter = ("estado",)
    readonly_fields = (
        "anuncio", "cliente", "paseador", "zona", "horario_pedido",
        "duracion_minutos", "numero_animales", "mensaje", "estado", "importe",
        "disponibilidad_respuesta", "creada_en", "respondida_en", "decidida_en",
    )

    def has_add_permission(self, request):
        return False

from django.contrib import admin

from .models import (
    Adopcion,
    CambioEstadoSolicitud,
    CitaAdopcion,
    NotaInternaSolicitud,
    SeguimientoAdopcion,
    SolicitudAdopcion,
)


@admin.register(SolicitudAdopcion)
class SolicitudAdopcionAdmin(admin.ModelAdmin):
    list_display = ("animal", "solicitante", "estado", "fecha_creacion")
    list_filter = ("estado",)
    search_fields = ("animal__nombre", "solicitante__username")


admin.site.register(CambioEstadoSolicitud)
admin.site.register(Adopcion)
admin.site.register(NotaInternaSolicitud)
admin.site.register(CitaAdopcion)
admin.site.register(SeguimientoAdopcion)

from django.contrib import admin

from .models import CategoriaForo, Hilo, MensajeForo, ReporteMensaje

admin.site.register(CategoriaForo)
admin.site.register(Hilo)
admin.site.register(MensajeForo)


@admin.register(ReporteMensaje)
class ReporteMensajeAdmin(admin.ModelAdmin):
    list_display = ("mensaje", "estado", "fecha_creacion", "moderador")
    list_filter = ("estado",)
    search_fields = ("motivo",)

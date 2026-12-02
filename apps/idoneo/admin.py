from django.contrib import admin

from .models import CuestionarioAdoptante, EvaluacionComportamiento, InformeIdoneidad

admin.site.register(CuestionarioAdoptante)
admin.site.register(EvaluacionComportamiento)


@admin.register(InformeIdoneidad)
class InformeIdoneidadAdmin(admin.ModelAdmin):
    list_display = ("solicitud", "estado", "fecha_generacion")
    list_filter = ("estado",)
    search_fields = ("solicitud__animal__nombre",)

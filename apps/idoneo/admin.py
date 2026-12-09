from django.contrib import admin

from .models import CuestionarioAdoptante, EvaluacionComportamiento, InformeIdoneidad


@admin.register(CuestionarioAdoptante)
class CuestionarioAdoptanteAdmin(admin.ModelAdmin):
    list_display = ("solicitud", "asignado_por", "fecha_asignacion", "fecha_envio")
    search_fields = ("solicitud__animal__nombre", "solicitud__solicitante__username")
    readonly_fields = ("solicitud", "formulario", "asignado_por", "fecha_asignacion", "historial", "respuestas", "fecha_envio")

    def has_add_permission(self, request):
        return False


@admin.register(EvaluacionComportamiento)
class EvaluacionComportamientoAdmin(admin.ModelAdmin):
    list_display = ("animal", "evaluador", "fecha")
    list_filter = ("animal__protectora", "compatibilidad_ninos", "compatibilidad_animales")
    search_fields = ("animal__nombre", "evaluador__username")
    readonly_fields = ("fecha",)


@admin.register(InformeIdoneidad)
class InformeIdoneidadAdmin(admin.ModelAdmin):
    list_display = ("solicitud", "estado", "fecha_generacion", "revisor")
    list_filter = ("estado", "solicitud__animal__protectora")
    search_fields = ("solicitud__animal__nombre", "solicitud__solicitante__username")
    # El informe se genera y revisa desde la app; el admin permite consultar el historial.
    readonly_fields = (
        "solicitud", "cuestionario", "evaluacion", "snapshot_cuestionario",
        "snapshot_formulario",
        "snapshot_evaluacion", "resultado_estructurado",
        "estado", "fecha_generacion", "revisor", "fecha_revision", "observaciones_revision",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

from django.conf import settings
from django.db import models

from apps.protectora.models import Animal


class CuestionarioAdoptante(models.Model):
    solicitud = models.OneToOneField(
        "adopciones.SolicitudAdopcion",
        on_delete=models.CASCADE,
        related_name="cuestionario_idoneidad",
    )
    # Django crea solicitud_id; declaro su tipo para que el editor lo reconozca.
    solicitud_id: int
    formulario = models.JSONField(default=dict, blank=True)
    asignado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cuestionarios_idoneidad_asignados",
    )
    fecha_asignacion = models.DateTimeField(null=True, blank=True)
    historial = models.JSONField(default=list, blank=True)
    respuestas = models.JSONField(default=dict)
    fecha_envio = models.DateTimeField(null=True, blank=True)

    @property
    def completado(self):
        return bool(self.respuestas)

    @property
    def version_asignacion(self):
        return self.fecha_asignacion.isoformat() if self.fecha_asignacion else ""

    def __str__(self):
        return f"Cuestionario solicitud #{self.solicitud_id}"


class EvaluacionComportamiento(models.Model):
    animal = models.ForeignKey(
        "protectora.Animal",
        on_delete=models.CASCADE,
        related_name="evaluaciones_comportamiento",
    )
    evaluador = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="evaluaciones_comportamiento",
    )
    fecha = models.DateTimeField(auto_now_add=True)
    observaciones = models.JSONField(default=dict)
    compatibilidad_ninos = models.CharField(
        max_length=20,
        choices=Animal.Compatibilidad.choices,
        default=Animal.Compatibilidad.SIN_EVALUAR,
    )
    compatibilidad_animales = models.CharField(
        max_length=20,
        choices=Animal.Compatibilidad.choices,
        default=Animal.Compatibilidad.SIN_EVALUAR,
    )

    def __str__(self):
        return f"Evaluación comportamiento {self.animal} ({self.fecha:%Y-%m-%d})"


class InformeIdoneidad(models.Model):
    class EstadoInforme(models.TextChoices):
        BORRADOR = "borrador", "Borrador"
        GENERADO = "generado", "Generado"
        REVISADO = "revisado", "Revisado"
        INFO_INSUFICIENTE = "info_insuficiente", "Información insuficiente"

    solicitud = models.ForeignKey(
        "adopciones.SolicitudAdopcion",
        on_delete=models.CASCADE,
        related_name="informes_idoneidad",
    )
    solicitud_id: int
    cuestionario = models.ForeignKey(
        CuestionarioAdoptante, on_delete=models.PROTECT, related_name="informes"
    )
    evaluacion = models.ForeignKey(
        EvaluacionComportamiento, on_delete=models.PROTECT, related_name="informes"
    )
    snapshot_cuestionario = models.JSONField(default=dict)
    snapshot_formulario = models.JSONField(default=dict, blank=True)
    snapshot_evaluacion = models.JSONField(default=dict)
    resultado_estructurado = models.JSONField(default=dict)
    estado = models.CharField(
        max_length=25, choices=EstadoInforme.choices, default=EstadoInforme.BORRADOR
    )
    fecha_generacion = models.DateTimeField(auto_now_add=True)
    revisor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="informes_idoneidad_revisados",
    )
    fecha_revision = models.DateTimeField(null=True, blank=True)
    observaciones_revision = models.TextField(blank=True)

    @property
    def respuestas_etiquetadas(self):
        preguntas = {p["id"]: p for p in self.snapshot_formulario.get("preguntas", [])}
        resultado = []
        for campo, valor in self.snapshot_cuestionario.items():
            pregunta = preguntas.get(campo, {})
            opciones = {o["valor"]: o["etiqueta"] for o in pregunta.get("opciones", [])}
            resultado.append((pregunta.get("etiqueta", campo.capitalize()), opciones.get(str(valor), valor)))
        return resultado

    def __str__(self):
        return f"Informe idoneidad #{self.pk} - Solicitud #{self.solicitud_id}"

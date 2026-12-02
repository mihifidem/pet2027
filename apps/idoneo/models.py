from django.conf import settings
from django.db import models


class CuestionarioAdoptante(models.Model):
    solicitud = models.OneToOneField(
        "adopciones.SolicitudAdopcion",
        on_delete=models.CASCADE,
        related_name="cuestionario_idoneidad",
    )
    respuestas = models.JSONField(default=dict)
    fecha_envio = models.DateTimeField(auto_now_add=True)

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
    cuestionario = models.ForeignKey(
        CuestionarioAdoptante, on_delete=models.PROTECT, related_name="informes"
    )
    evaluacion = models.ForeignKey(
        EvaluacionComportamiento, on_delete=models.PROTECT, related_name="informes"
    )
    snapshot_cuestionario = models.JSONField(default=dict)
    snapshot_evaluacion = models.JSONField(default=dict)
    resultado_estructurado = models.JSONField(default=dict)
    estado = models.CharField(
        max_length=25, choices=EstadoInforme.choices, default=EstadoInforme.BORRADOR
    )
    fecha_generacion = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Informe idoneidad #{self.pk} - Solicitud #{self.solicitud_id}"

from django.conf import settings
from django.db import models


class BusquedaGuardada(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="busquedas_guardadas",
    )
    nombre = models.CharField(max_length=120)
    filtros = models.JSONField(default=dict)
    alertas_activas = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.nombre} ({self.usuario})"


class AlertaAnimal(models.Model):
    busqueda_guardada = models.ForeignKey(
        BusquedaGuardada, on_delete=models.CASCADE, related_name="alertas"
    )
    animal = models.ForeignKey(
        "protectora.Animal", on_delete=models.CASCADE, related_name="alertas_generadas"
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_lectura = models.DateTimeField(blank=True, null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["busqueda_guardada", "animal"],
                name="unique_alerta_busqueda_animal",
            )
        ]

    def __str__(self):
        return f"Alerta: {self.animal} para {self.busqueda_guardada.nombre}"


class UbicacionLocalidad(models.Model):
    localidad = models.CharField(max_length=120)
    provincia = models.CharField(max_length=120)
    latitud = models.FloatField(null=True)
    longitud = models.FloatField(null=True)
    consultada_en = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["localidad", "provincia"], name="unique_ubicacion_localidad"
            )
        ]


class ControlGeocodificacion(models.Model):
    ultima_consulta = models.DateTimeField(null=True)

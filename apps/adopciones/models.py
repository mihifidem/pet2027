from django.conf import settings
from django.db import models


class SolicitudAdopcion(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        EN_REVISION = "en_revision", "En revisión"
        APROBADA = "aprobada", "Aprobada"
        RECHAZADA = "rechazada", "Rechazada"
        RETIRADA = "retirada", "Retirada"

    animal = models.ForeignKey(
        "protectora.Animal",
        on_delete=models.CASCADE,
        related_name="solicitudes_adopcion",
    )
    solicitante = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="solicitudes_adopcion",
    )
    mensaje = models.TextField()
    estado = models.CharField(
        max_length=20, choices=Estado.choices, default=Estado.PENDIENTE
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Solicitud #{self.pk} - {self.animal} ({self.get_estado_display()})"


class CambioEstadoSolicitud(models.Model):
    solicitud = models.ForeignKey(
        SolicitudAdopcion, on_delete=models.CASCADE, related_name="cambios_estado"
    )
    estado_anterior = models.CharField(max_length=20, blank=True)
    estado_nuevo = models.CharField(max_length=20)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="cambios_solicitud",
    )
    fecha = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.solicitud}: {self.estado_anterior} -> {self.estado_nuevo}"


class NotaInternaSolicitud(models.Model):
    solicitud = models.ForeignKey(
        SolicitudAdopcion, on_delete=models.CASCADE, related_name="notas_internas"
    )
    autor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="notas_solicitud",
    )
    texto = models.TextField()
    fecha = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Nota en solicitud #{self.solicitud_id}"


class CitaAdopcion(models.Model):
    class Modalidad(models.TextChoices):
        PRESENCIAL = "presencial", "Presencial"
        ONLINE = "online", "Online"
        TELEFONICA = "telefonica", "Telefónica"

    class EstadoCita(models.TextChoices):
        PROPUESTA = "propuesta", "Propuesta"
        ACEPTADA = "aceptada", "Aceptada"
        RECHAZADA = "rechazada", "Rechazada"
        COMPLETADA = "completada", "Completada"
        CANCELADA = "cancelada", "Cancelada"

    solicitud = models.ForeignKey(
        SolicitudAdopcion, on_delete=models.CASCADE, related_name="citas"
    )
    fecha_hora = models.DateTimeField()
    lugar_o_modalidad = models.CharField(max_length=150)
    modalidad = models.CharField(
        max_length=20, choices=Modalidad.choices, default=Modalidad.PRESENCIAL
    )
    estado = models.CharField(
        max_length=20, choices=EstadoCita.choices, default=EstadoCita.PROPUESTA
    )

    def __str__(self):
        return f"Cita solicitud #{self.solicitud_id} ({self.fecha_hora:%Y-%m-%d %H:%M})"


class Adopcion(models.Model):
    solicitud = models.OneToOneField(
        SolicitudAdopcion, on_delete=models.PROTECT, related_name="adopcion_formalizada"
    )
    animal = models.ForeignKey(
        "protectora.Animal", on_delete=models.PROTECT, related_name="adopciones"
    )
    fecha_formalizacion = models.DateTimeField(auto_now_add=True)
    activa = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["animal"],
                condition=models.Q(activa=True),
                name="unique_adopcion_activa_por_animal",
            )
        ]

    def __str__(self):
        return f"Adopción de {self.animal} ({self.fecha_formalizacion:%Y-%m-%d})"


class SeguimientoAdopcion(models.Model):
    adopcion = models.ForeignKey(
        Adopcion, on_delete=models.CASCADE, related_name="seguimientos"
    )
    fecha = models.DateField()
    responsable = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="seguimientos_realizados",
    )
    observaciones = models.TextField()

    def __str__(self):
        return f"Seguimiento {self.adopcion} - {self.fecha}"

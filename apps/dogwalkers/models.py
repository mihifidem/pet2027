from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models

from apps.petadvisor.models import Servicio


CATEGORIA_PASEO = "dog-walker"


class PerfilPaseador(models.Model):
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil_paseador"
    )
    presentacion = models.TextField()
    experiencia = models.TextField()

    def __str__(self):
        return str(self.usuario)


class AnuncioPaseo(models.Model):
    perfil = models.ForeignKey(
        PerfilPaseador, on_delete=models.CASCADE, related_name="anuncios"
    )
    servicio = models.OneToOneField(
        Servicio, on_delete=models.CASCADE, related_name="anuncio_paseo"
    )
    zona_cobertura = models.CharField(max_length=200)
    disponibilidad = models.TextField()
    tarifa_orientativa = models.DecimalField(
        max_digits=10, decimal_places=2, blank=True, null=True,
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="Precio orientativo en EUR; el presupuesto final se responde por separado.",
    )
    activo = models.BooleanField(default=True)

    def clean(self):
        super().clean()
        if self.servicio_id and self.perfil_id:
            if self.servicio.responsable_id != self.perfil.usuario_id:
                raise ValidationError(
                    {"servicio": "El servicio debe pertenecer al paseador del perfil."}
                )
            if self.servicio.categoria.slug != CATEGORIA_PASEO:
                raise ValidationError(
                    {"servicio": "Selecciona un servicio de la categoría Dog walker."}
                )

    def __str__(self):
        return str(self.servicio)


class SolicitudPresupuesto(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        RESPONDIDA = "respondida", "Respondida"
        ACEPTADA = "aceptada", "Aceptada"
        RECHAZADA = "rechazada", "Rechazada"

    anuncio = models.ForeignKey(
        AnuncioPaseo, on_delete=models.PROTECT, related_name="solicitudes"
    )
    cliente = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="presupuestos_enviados",
    )
    # Mantiene al destinatario original aunque cambie el responsable del servicio.
    paseador = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="presupuestos_recibidos",
    )
    zona = models.CharField(max_length=200)
    horario_pedido = models.TextField()
    duracion_minutos = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)]
    )
    numero_animales = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)]
    )
    mensaje = models.TextField(blank=True)
    estado = models.CharField(
        max_length=20, choices=Estado.choices, default=Estado.PENDIENTE
    )
    importe = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    disponibilidad_respuesta = models.TextField(blank=True)
    creada_en = models.DateTimeField(auto_now_add=True)
    respondida_en = models.DateTimeField(null=True, blank=True)
    decidida_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-creada_en", "-pk"]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(cliente=models.F("paseador")),
                name="dogwalkers_cliente_distinto_paseador",
            ),
            models.CheckConstraint(
                condition=models.Q(duracion_minutos__gte=1, numero_animales__gte=1),
                name="dogwalkers_peticion_cantidades_positivas",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        estado="pendiente", importe__isnull=True,
                        disponibilidad_respuesta="", respondida_en__isnull=True,
                        decidida_en__isnull=True,
                    )
                    | (
                        models.Q(
                            estado="respondida", importe__isnull=False, importe__gte=0,
                            respondida_en__isnull=False, decidida_en__isnull=True,
                        )
                        & ~models.Q(disponibilidad_respuesta="")
                    )
                    | (
                        models.Q(
                            estado__in=["aceptada", "rechazada"],
                            importe__isnull=False, importe__gte=0,
                            respondida_en__isnull=False, decidida_en__isnull=False,
                        )
                        & ~models.Q(disponibilidad_respuesta="")
                    )
                ),
                name="dogwalkers_presupuesto_estado_coherente",
            ),
        ]

    def __str__(self):
        return f"Presupuesto #{self.pk} - {self.anuncio} ({self.get_estado_display()})"

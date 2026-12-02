from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class CategoriaServicio(models.Model):
    nombre = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)

    def __str__(self):
        return self.nombre


class Servicio(models.Model):
    class EstadoPublicacion(models.TextChoices):
        BORRADOR = "borrador", "Borrador"
        PUBLICADO = "publicado", "Publicado"
        OCULTO = "oculto", "Oculto"

    responsable = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="servicios_petadvisor",
    )
    categoria = models.ForeignKey(
        CategoriaServicio, on_delete=models.PROTECT, related_name="servicios"
    )
    nombre = models.CharField(max_length=150)
    descripcion = models.TextField()
    municipio = models.CharField(max_length=120)
    provincia = models.CharField(max_length=120)
    contacto_publico = models.CharField(max_length=255)
    estado_publicacion = models.CharField(
        max_length=20,
        choices=EstadoPublicacion.choices,
        default=EstadoPublicacion.BORRADOR,
    )
    creado_en = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.nombre} ({self.municipio})"


class ValoracionServicio(models.Model):
    servicio = models.ForeignKey(
        Servicio, on_delete=models.CASCADE, related_name="valoraciones"
    )
    autor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="valoraciones_servicio",
    )
    puntuacion = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comentario = models.TextField(blank=True)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["servicio", "autor"], name="unique_valoracion_usuario_servicio"
            )
        ]

    def __str__(self):
        return f"{self.puntuacion}/5 en {self.servicio} por {self.autor}"


class FavoritoServicio(models.Model):
    servicio = models.ForeignKey(
        Servicio, on_delete=models.CASCADE, related_name="favoritos"
    )
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="favoritos_servicio",
    )
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["servicio", "usuario"], name="unique_favorito_usuario_servicio"
            )
        ]

    def __str__(self):
        return f"Favorito: {self.servicio} ({self.usuario})"

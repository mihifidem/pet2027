from django.conf import settings
from django.db import models


class CategoriaForo(models.Model):
    nombre = models.CharField(max_length=120)
    descripcion = models.TextField(blank=True)
    slug = models.SlugField(unique=True)
    orden = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["orden", "nombre"]

    def __str__(self):
        return self.nombre


class Hilo(models.Model):
    class EstadoHilo(models.TextChoices):
        ABIERTO = "abierto", "Abierto"
        CERRADO = "cerrado", "Cerrado"

    categoria = models.ForeignKey(
        CategoriaForo, on_delete=models.CASCADE, related_name="hilos"
    )
    autor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="hilos_foro"
    )
    titulo = models.CharField(max_length=200)
    estado = models.CharField(
        max_length=20, choices=EstadoHilo.choices, default=EstadoHilo.ABIERTO
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.titulo


class MensajeForo(models.Model):
    class Visibilidad(models.TextChoices):
        VISIBLE = "visible", "Visible"
        OCULTO = "oculto", "Oculto"

    hilo = models.ForeignKey(Hilo, on_delete=models.CASCADE, related_name="mensajes")
    autor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="mensajes_foro"
    )
    contenido = models.TextField()
    visibilidad = models.CharField(
        max_length=20, choices=Visibilidad.choices, default=Visibilidad.VISIBLE
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_edicion = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Mensaje #{self.pk} en {self.hilo}"


class ReporteMensaje(models.Model):
    class EstadoReporte(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        RESUELTO = "resuelto", "Resuelto"
        DESCARTADO = "descartado", "Descartado"

    mensaje = models.ForeignKey(
        MensajeForo, on_delete=models.CASCADE, related_name="reportes"
    )
    usuario_reporta = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reportes_enviados",
    )
    motivo = models.TextField()
    estado = models.CharField(
        max_length=20, choices=EstadoReporte.choices, default=EstadoReporte.PENDIENTE
    )
    moderador = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reportes_moderados",
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_resolucion = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return f"Reporte #{self.pk} ({self.get_estado_display()})"

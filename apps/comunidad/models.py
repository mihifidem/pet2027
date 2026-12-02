from django.conf import settings
from django.db import models


class CategoriaArticulo(models.Model):
    nombre = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)

    def __str__(self):
        return self.nombre


class Articulo(models.Model):
    class EstadoArticulo(models.TextChoices):
        BORRADOR = "borrador", "Borrador"
        PUBLICADO = "publicado", "Publicado"
        ARCHIVADO = "archivado", "Archivado"

    autor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="articulos_blog",
    )
    categoria = models.ForeignKey(
        CategoriaArticulo, on_delete=models.PROTECT, related_name="articulos"
    )
    titulo = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    resumen = models.TextField()
    contenido = models.TextField()
    imagen = models.ImageField(upload_to="blog/%Y/%m/", blank=True, null=True)
    estado = models.CharField(
        max_length=20, choices=EstadoArticulo.choices, default=EstadoArticulo.BORRADOR
    )
    fecha_publicacion = models.DateTimeField(blank=True, null=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.titulo

    class Meta:
        permissions = [("publicar_articulo", "Puede publicar y archivar artículos")]

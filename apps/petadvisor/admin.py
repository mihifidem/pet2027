from django.contrib import admin

from .models import CategoriaServicio, FavoritoServicio, Servicio, ValoracionServicio

admin.site.register(CategoriaServicio)


@admin.register(Servicio)
class ServicioAdmin(admin.ModelAdmin):
    list_display = ("nombre", "municipio", "categoria", "estado_publicacion")
    list_filter = ("categoria", "estado_publicacion")
    search_fields = ("nombre", "municipio")


admin.site.register(FavoritoServicio)
admin.site.register(ValoracionServicio)

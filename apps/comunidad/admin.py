from django.contrib import admin

from .models import Articulo, CategoriaArticulo

admin.site.register(CategoriaArticulo)


@admin.register(Articulo)
class ArticuloAdmin(admin.ModelAdmin):
    list_display = ("titulo", "autor", "categoria", "estado")
    list_filter = ("estado", "categoria")
    search_fields = ("titulo",)

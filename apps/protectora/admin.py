from django.contrib import admin

from .models import Animal, FotoAnimal, MiembroProtectora, Protectora

admin.site.register(Protectora)
admin.site.register(MiembroProtectora)


@admin.register(Animal)
class AnimalAdmin(admin.ModelAdmin):
    list_display = (
        "nombre",
        "especie",
        "protectora",
        "estado_publicacion",
        "estado_disponibilidad",
    )
    list_filter = ("especie", "estado_publicacion", "estado_disponibilidad")
    search_fields = ("nombre", "protectora__nombre")


admin.site.register(FotoAnimal)

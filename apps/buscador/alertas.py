from apps.protectora.models import Animal

from .models import AlertaAnimal, BusquedaGuardada


def catalogo(filtros):
    animales = Animal.objects.filter(
        estado_publicacion="publicado", estado_disponibilidad="disponible"
    )
    campos = {
        "especie": "especie",
        "tamano": "tamano",
        "provincia": "protectora__provincia__iexact",
    }
    condiciones = {
        campo: filtros[clave] for clave, campo in campos.items() if filtros.get(clave)
    }
    return animales.filter(**condiciones)


def avisar(animal):
    for busqueda in BusquedaGuardada.objects.filter(alertas_activas=True):
        if catalogo(busqueda.filtros).filter(pk=animal.pk).exists():
            AlertaAnimal.objects.get_or_create(
                busqueda_guardada=busqueda, animal=animal
            )

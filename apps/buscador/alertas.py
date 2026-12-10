from django.utils import timezone

from apps.protectora.models import Animal

from .models import AlertaAnimal, BusquedaGuardada


def catalogo(filtros):
    animales = Animal.objects.filter(
        estado_publicacion="publicado", estado_disponibilidad="disponible"
    )
    campos = {
        "especie": "especie",
        "sexo": "sexo",
        "tamano": "tamano",
        "provincia": "protectora__provincia__iexact",
        "raza": "raza__icontains",
    }
    condiciones = {
        campo: filtros[clave] for clave, campo in campos.items() if filtros.get(clave)
    }
    animales = animales.filter(**condiciones)
    if filtros.get("compatibilidad_ninos"):
        animales = animales.filter(compatibilidad_ninos=Animal.Compatibilidad.APTO)
    if filtros.get("compatibilidad_animales"):
        animales = animales.filter(compatibilidad_animales=Animal.Compatibilidad.APTO)

    hoy = timezone.localdate()
    edad_min = filtros.get("edad_min")
    edad_max = filtros.get("edad_max")
    if edad_min not in (None, ""):
        animales = animales.filter(
            fecha_nacimiento_estimada__lte=_hace_anios(hoy, int(edad_min))
        )
    if edad_max not in (None, ""):
        animales = animales.filter(
            fecha_nacimiento_estimada__gt=_hace_anios(hoy, int(edad_max) + 1)
        )
    return animales


def _hace_anios(fecha, anios):
    try:
        return fecha.replace(year=fecha.year - anios)
    except ValueError:
        return fecha.replace(year=fecha.year - anios, day=28)


def avisar(animal):
    for busqueda in BusquedaGuardada.objects.filter(alertas_activas=True):
        if catalogo(busqueda.filtros).filter(pk=animal.pk).exists():
            AlertaAnimal.objects.get_or_create(
                busqueda_guardada=busqueda, animal=animal
            )

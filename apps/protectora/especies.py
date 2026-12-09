"""Especies compartidas por fichas, búsquedas y formularios de idoneidad."""

import json
import re
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured


ARCHIVO_ESPECIES = Path(__file__).resolve().parent / "datos" / "especies.json"
LONGITUD_CODIGO_ESPECIE = 20


def codigo_especie_valido(codigo):
    return (
        isinstance(codigo, str)
        and len(codigo) <= LONGITUD_CODIGO_ESPECIE
        and re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", codigo) is not None
    )


def cargar_especies():
    try:
        datos = json.loads(ARCHIVO_ESPECIES.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ImproperlyConfigured(f"No se puede cargar el catálogo de especies: {error}") from error
    especies = datos.get("especies") if isinstance(datos, dict) else None
    if not isinstance(especies, list) or not especies:
        raise ImproperlyConfigured("El catálogo debe contener una lista de especies no vacía.")
    codigos = set()
    for especie in especies:
        if not isinstance(especie, dict) or not codigo_especie_valido(especie.get("id")):
            raise ImproperlyConfigured("Cada especie necesita un id de hasta 20 caracteres: letras minúsculas, números y guiones.")
        nombre = especie.get("nombre")
        if not isinstance(nombre, str) or not nombre.strip():
            raise ImproperlyConfigured(f"Falta el nombre de la especie {especie['id']}.")
        if especie["id"] in codigos:
            raise ImproperlyConfigured(f"Especie repetida: {especie['id']}.")
        codigos.add(especie["id"])
    return especies


def opciones_especie():
    # Callable de Django: los cambios del JSON se leen al usar las opciones.
    return [(especie["id"], especie["nombre"]) for especie in cargar_especies()]

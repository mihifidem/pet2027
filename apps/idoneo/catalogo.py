"""Catálogo de formularios: un archivo JSON completo por especie y nivel."""

import json
import re
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

from apps.protectora.especies import codigo_especie_valido, opciones_especie


DIRECTORIO_FORMULARIOS = Path(__file__).resolve().parent / "datos" / "formularios"


def validar_formulario(formulario):
    def exigir(condicion, mensaje):
        if not condicion:
            raise ImproperlyConfigured(f"Formulario de idoneidad inválido: {mensaje}.")

    exigir(isinstance(formulario, dict), "se esperaba un objeto JSON")
    exigir(bool(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", str(formulario.get("id", "")))), "id incorrecto")
    # Las copias históricas siguen siendo legibles aunque cambie el catálogo.
    exigir(codigo_especie_valido(formulario.get("especie")), "código de especie incorrecto")
    exigir(type(formulario.get("version")) is int and formulario["version"] > 0, "versión incorrecta")
    exigir(type(formulario.get("nivel")) is int and formulario["nivel"] > 0, "nivel incorrecto")
    for campo in ("nombre", "descripcion", "dificultad"):
        exigir(isinstance(formulario.get(campo), str) and bool(formulario[campo].strip()), f"falta {campo}")
    preguntas = formulario.get("preguntas")
    exigir(isinstance(preguntas, list) and bool(preguntas), "faltan preguntas")
    ids = set()
    for pregunta in preguntas:
        exigir(isinstance(pregunta, dict), "pregunta incorrecta")
        identificador = pregunta.get("id", "")
        exigir(isinstance(identificador, str) and bool(re.fullmatch(r"[a-z][a-z0-9_]*", identificador)), "id de pregunta incorrecto")
        exigir(identificador not in ids, "pregunta repetida")
        exigir(identificador != "version_asignacion", "id de pregunta reservado")
        ids.add(identificador)
        exigir(isinstance(pregunta.get("etiqueta"), str) and bool(pregunta["etiqueta"].strip()), "falta etiqueta")
        exigir(pregunta.get("tipo") in ("texto", "opcion", "numero"), "tipo de pregunta desconocido")
        exigir(type(pregunta.get("obligatoria")) is bool, "falta obligatoriedad")
        exigir(isinstance(pregunta.get("ayuda", ""), str), "ayuda incorrecta")
        if pregunta["tipo"] == "texto":
            exigir(type(pregunta.get("max_longitud")) is int and 1 <= pregunta["max_longitud"] <= 5000, "longitud incorrecta")
        elif pregunta["tipo"] == "numero":
            minimo, maximo = pregunta.get("minimo"), pregunta.get("maximo")
            exigir(type(minimo) is int and type(maximo) is int and minimo <= maximo, "límites incorrectos")
        else:
            opciones = pregunta.get("opciones")
            exigir(isinstance(opciones, list) and len(opciones) >= 2, "faltan opciones")
            valores = set()
            for opcion in opciones:
                exigir(isinstance(opcion, dict), "opción incorrecta")
                exigir(all(isinstance(opcion.get(c), str) and bool(opcion[c].strip()) for c in ("valor", "etiqueta")), "opción sin valor o etiqueta")
                exigir(opcion["valor"] not in valores, "opción repetida")
                valores.add(opcion["valor"])
    return formulario


def formularios_por_especie(especie):
    if not codigo_especie_valido(especie) or especie not in dict(opciones_especie()):
        return []
    formularios = []
    for archivo in sorted((DIRECTORIO_FORMULARIOS / especie).glob("*.json")):
        try:
            formulario = validar_formulario(json.loads(archivo.read_text(encoding="utf-8")))
        except (ValueError, OSError, ImproperlyConfigured) as error:
            raise ImproperlyConfigured(f"No se puede cargar {archivo.name}: {error}") from error
        if formulario["especie"] != especie:
            raise ImproperlyConfigured(f"La especie de {archivo.name} no coincide con su carpeta.")
        formularios.append(formulario)
    if len({f["id"] for f in formularios}) != len(formularios):
        raise ImproperlyConfigured("Hay identificadores de formulario repetidos.")
    return sorted(formularios, key=lambda f: (f["nivel"], f["id"]))


def catalogo_especies():
    return [
        {"id": codigo, "nombre": nombre, "formularios": formularios_por_especie(codigo)}
        for codigo, nombre in opciones_especie()
    ]

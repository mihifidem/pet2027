import json
import logging
import math
import time
from datetime import timedelta
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from .models import ControlGeocodificacion, UbicacionLocalidad

logger = logging.getLogger(__name__)


class ErrorGeocodificacion(Exception):
    pass


def _consultar_servicio(localidad, provincia):
    params = urlencode({
        "city": localidad,
        "state": provincia,
        "format": "jsonv2",
        "limit": 1,
    })
    endpoint = getattr(
        settings, "GEOCODIFICADOR_URL", "https://nominatim.openstreetmap.org/search"
    )
    request = Request(
        f"{endpoint}?{params}",
        headers={"User-Agent": "PET-Adopciones/1.0", "Accept": "application/json"},
    )
    try:
        with urlopen(request, timeout=5) as response:
            datos = json.load(response)
        if not isinstance(datos, list):
            raise ValueError("Respuesta de geocodificación inválida")
        if not datos:
            return None
        latitud = float(datos[0]["lat"])
        longitud = float(datos[0]["lon"])
        if not (math.isfinite(latitud) and math.isfinite(longitud)):
            raise ValueError("Coordenadas no válidas")
        if not (-90 <= latitud <= 90 and -180 <= longitud <= 180):
            raise ValueError("Coordenadas fuera de rango")
        return latitud, longitud
    except (OSError, URLError, ValueError, TypeError, KeyError, IndexError) as exc:
        raise ErrorGeocodificacion("No se pudo consultar la ubicación.") from exc


def _ubicacion_cache(localidad, provincia):
    return UbicacionLocalidad.objects.filter(
        localidad=localidad,
        provincia=provincia,
        consultada_en__gte=timezone.now() - timedelta(days=30),
    ).first()


def localizar(localidad, provincia):
    localidad = localidad.strip().casefold()
    provincia = provincia.strip().casefold()
    if not localidad or not provincia:
        raise ErrorGeocodificacion("La localidad y la provincia son necesarias.")
    ubicacion = _ubicacion_cache(localidad, provincia)
    if ubicacion:
        return (ubicacion.latitud, ubicacion.longitud) if ubicacion.latitud is not None else None

    error = None
    resultado = None
    with transaction.atomic():
        ControlGeocodificacion.objects.get_or_create(pk=1)
        # The write serializes requests across processes, including on SQLite.
        ControlGeocodificacion.objects.filter(pk=1).update(ultima_consulta=F("ultima_consulta"))
        control = ControlGeocodificacion.objects.get(pk=1)
        ubicacion = _ubicacion_cache(localidad, provincia)
        if ubicacion:
            return (ubicacion.latitud, ubicacion.longitud) if ubicacion.latitud is not None else None
        if control.ultima_consulta:
            espera = 1 - (timezone.now() - control.ultima_consulta).total_seconds()
            if espera > 0:
                time.sleep(espera)
        try:
            resultado = _consultar_servicio(localidad, provincia)
        except ErrorGeocodificacion as exc:
            error = exc
            logger.warning("Error al consultar el geocodificador: %s", exc)
        control.ultima_consulta = timezone.now()
        control.save(update_fields=["ultima_consulta"])
        if error is None:
            UbicacionLocalidad.objects.update_or_create(
                localidad=localidad,
                provincia=provincia,
                defaults={
                    "latitud": resultado[0] if resultado else None,
                    "longitud": resultado[1] if resultado else None,
                    "consultada_en": timezone.now(),
                },
            )
    if error is not None:
        raise error
    return resultado

import logging

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import OperationalError
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from .alertas import catalogo
from .forms import Filtros
from .geocodificacion import ErrorGeocodificacion, localizar
from .models import AlertaAnimal, BusquedaGuardada

logger = logging.getLogger(__name__)


def inicio(request):
    form = Filtros(request.GET)
    resultados = catalogo(form.cleaned_data) if form.is_valid() else catalogo({}).none()
    pagina = Paginator(
        resultados.order_by("pk").prefetch_related("fotos"), 10
    ).get_page(request.GET.get("page"))
    query = request.GET.copy()
    query.pop("page", None)
    return render(
        request,
        "buscador/catalogo.html",
        {"form": form, "pagina": pagina, "query": query.urlencode()},
    )


@require_GET
def mapa(request):
    form = Filtros(request.GET)
    lugares = {}
    if form.is_valid():
        for animal in catalogo(form.cleaned_data).select_related("protectora").order_by("pk"):
            protectora = animal.protectora
            clave = (protectora.localidad.strip().casefold(), protectora.provincia.strip().casefold())
            if clave not in lugares:
                lugares[clave] = {
                    "localidad": protectora.localidad,
                    "provincia": protectora.provincia,
                    "ubicacion_url": reverse("buscador:ubicacion", args=[protectora.pk]),
                    "animales": [],
                }
            lugares[clave]["animales"].append({
                "nombre": animal.nombre,
                "url": reverse("protectora:detalle", args=[animal.pk]),
            })
    query = request.GET.copy()
    query.pop("page", None)
    respuesta = render(request, "buscador/mapa.html", {
        "lugares": list(lugares.values()), "query": query.urlencode(), "form": form,
    })
    respuesta["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return respuesta


@require_GET
def ubicacion(request, pk):
    animal = catalogo({}).filter(protectora_id=pk).select_related("protectora").first()
    if animal is None:
        return JsonResponse({"error": "No hay animales disponibles en esta protectora."}, status=404)
    protectora = animal.protectora
    try:
        coordenadas = localizar(protectora.localidad.strip(), protectora.provincia.strip())
    except (ErrorGeocodificacion, OperationalError):
        logger.warning("No se pudo obtener una ubicación para el mapa.", exc_info=True)
        return JsonResponse({"error": "No se pudo consultar la ubicación."}, status=503)
    if coordenadas is None:
        return JsonResponse({"encontrada": False})
    return JsonResponse({"encontrada": True, "latitud": coordenadas[0], "longitud": coordenadas[1]})


@login_required
@require_POST
def guardar(request):
    form = Filtros(request.POST)
    nombre = request.POST.get("nombre", "").strip()
    if not form.is_valid() or not 1 <= len(nombre) <= 120:
        return HttpResponseBadRequest("Revisa el nombre y los filtros.")
    BusquedaGuardada.objects.create(
        usuario=request.user, nombre=nombre, filtros=form.cleaned_data
    )
    return redirect("buscador:avisos")


@login_required
def avisos(request):
    return render(
        request,
        "buscador/avisos.html",
        {
            "busquedas": BusquedaGuardada.objects.filter(usuario=request.user),
            "avisos": AlertaAnimal.objects.filter(
                busqueda_guardada__usuario=request.user
            ),
        },
    )

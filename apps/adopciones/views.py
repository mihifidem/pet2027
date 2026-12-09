from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from apps.protectora.models import Animal, Protectora

from .forms import SolicitudAdopcionForm
from .models import Adopcion, CambioEstadoSolicitud, SolicitudAdopcion


@login_required
def inicio(request, entidad=None):
    centro = None
    solicitudes = SolicitudAdopcion.objects.select_related(
        "animal", "animal__protectora", "solicitante", "cuestionario_idoneidad"
    )
    if entidad is not None:
        centro = get_object_or_404(
            Protectora, pk=entidad, miembros__usuario=request.user
        )
        solicitudes = solicitudes.filter(animal__protectora=centro)
    return render(
        request,
        "adopciones/panel.html",
        {
            "centro": centro,
            "mias": solicitudes.filter(solicitante=request.user),
            "gestion": solicitudes.filter(
                animal__protectora__miembros__usuario=request.user
            ),
        },
    )


@login_required
@transaction.atomic
def solicitar(request, pk):
    animal = get_object_or_404(
        Animal.objects.select_for_update(),
        pk=pk,
        estado_publicacion="publicado",
        estado_disponibilidad="disponible",
    )
    form = SolicitudAdopcionForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        solicitud = form.save(commit=False)
        solicitud.animal = animal
        solicitud.solicitante = request.user
        solicitud.save()
        return redirect("adopciones:inicio")
    return render(
        request,
        "formulario.html",
        {"titulo": f"Solicitar a {animal.nombre}", "form": form},
    )


@login_required
@require_POST
@transaction.atomic
def cambiar(request, pk, estado):
    solicitudes = SolicitudAdopcion.objects.select_for_update()
    if estado == "retirada":
        solicitudes = solicitudes.filter(solicitante=request.user)
    else:
        solicitudes = solicitudes.filter(
            animal__protectora__miembros__usuario=request.user
        )
    s = get_object_or_404(solicitudes, pk=pk)
    permitidos = {
        "pendiente": ["en_revision", "retirada"],
        "en_revision": ["aprobada", "rechazada", "retirada"],
    }
    if estado not in permitidos.get(s.estado, []):
        return HttpResponseBadRequest("Transición no permitida.")
    CambioEstadoSolicitud.objects.create(
        solicitud=s, estado_anterior=s.estado, estado_nuevo=estado, usuario=request.user
    )
    s.estado = estado
    s.save()
    return redirect("adopciones:inicio")


@login_required
@require_POST
@transaction.atomic
def formalizar(request, pk):
    s = get_object_or_404(
        SolicitudAdopcion,
        pk=pk,
        animal__protectora__miembros__usuario=request.user,
        estado="aprobada",
    )
    a = get_object_or_404(Animal.objects.select_for_update(), pk=s.animal_id)
    if (
        a.estado_disponibilidad == "adoptado"
        or Adopcion.objects.filter(animal=a, activa=True).exists()
    ):
        return HttpResponseBadRequest("Ya existe una adopción.")
    Adopcion.objects.create(animal=a, solicitud=s)
    a.estado_disponibilidad = "adoptado"
    a.save(update_fields=["estado_disponibilidad"])
    return redirect("adopciones:inicio")

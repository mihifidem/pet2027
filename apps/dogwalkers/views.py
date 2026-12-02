from django.contrib.auth.decorators import login_required
from django.db.models import F
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.petadvisor.models import Servicio

from .forms import (
    AnuncioPaseoForm, PerfilPaseadorForm, RespuestaPresupuestoForm,
    SolicitudPresupuestoForm,
)
from .models import AnuncioPaseo, CATEGORIA_PASEO, PerfilPaseador, SolicitudPresupuesto


def anuncios_publicos():
    return AnuncioPaseo.objects.select_related(
        "servicio", "perfil__usuario"
    ).filter(
        activo=True,
        servicio__estado_publicacion=Servicio.EstadoPublicacion.PUBLICADO,
        servicio__categoria__slug=CATEGORIA_PASEO,
        servicio__responsable=F("perfil__usuario"),
    )


def inicio(request):
    return render(
        request, "dogwalkers/catalogo.html", {"anuncios": anuncios_publicos()}
    )


def detalle(request, pk):
    anuncio = get_object_or_404(anuncios_publicos(), pk=pk)
    return render(request, "dogwalkers/detalle.html", {"anuncio": anuncio})


@login_required
def perfil(request):
    actual = PerfilPaseador.objects.filter(usuario=request.user).first()
    form = PerfilPaseadorForm(
        request.POST if request.method == "POST" else None,
        instance=actual or PerfilPaseador(usuario=request.user),
    )
    if request.method == "POST" and form.is_valid():
        PerfilPaseador.objects.update_or_create(
            usuario=request.user, defaults=form.cleaned_data
        )
        return redirect("dogwalkers:bandejas")
    return render(
        request, "formulario.html", {"titulo": "Perfil de paseador", "form": form}
    )


@login_required
def anuncio(request, pk=None):
    if pk:
        actual = get_object_or_404(
            AnuncioPaseo, pk=pk, perfil__usuario=request.user
        )
    else:
        perfil_actual = PerfilPaseador.objects.filter(usuario=request.user).first()
        if perfil_actual is None:
            return render(request, "dogwalkers/perfil_requerido.html", status=400)
        actual = AnuncioPaseo(perfil=perfil_actual)
    form = AnuncioPaseoForm(
        request.POST if request.method == "POST" else None,
        instance=actual, usuario=request.user,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("dogwalkers:bandejas")
    return render(
        request, "formulario.html", {"titulo": "Anuncio de paseos", "form": form}
    )


@login_required
def pedir(request, pk):
    anuncio_actual = get_object_or_404(anuncios_publicos(), pk=pk)
    if anuncio_actual.perfil.usuario_id == request.user.pk:
        return HttpResponseBadRequest("No puedes pedirte un presupuesto a ti mismo.")
    solicitud = SolicitudPresupuesto(
        anuncio=anuncio_actual,
        cliente=request.user,
        paseador=anuncio_actual.perfil.usuario,
    )
    form = SolicitudPresupuestoForm(
        request.POST if request.method == "POST" else None, instance=solicitud
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("dogwalkers:bandejas")
    return render(
        request, "dogwalkers/pedir.html",
        {"anuncio": anuncio_actual, "form": form},
    )


@login_required
def bandejas(request):
    solicitudes = SolicitudPresupuesto.objects.select_related(
        "anuncio__servicio", "cliente", "paseador"
    )
    return render(
        request, "dogwalkers/bandejas.html",
        {
            "enviadas": solicitudes.filter(cliente=request.user),
            "recibidas": solicitudes.filter(paseador=request.user),
            "anuncios": AnuncioPaseo.objects.filter(
                perfil__usuario=request.user
            ).select_related("servicio"),
        },
    )


@login_required
def responder(request, pk):
    solicitud = get_object_or_404(
        SolicitudPresupuesto, pk=pk, paseador=request.user
    )
    if solicitud.estado != SolicitudPresupuesto.Estado.PENDIENTE:
        return HttpResponseBadRequest("Esta solicitud ya tiene una respuesta.")
    form = RespuestaPresupuestoForm(
        request.POST if request.method == "POST" else None
    )
    if request.method == "POST" and form.is_valid():
        actualizadas = SolicitudPresupuesto.objects.filter(
            pk=solicitud.pk, paseador=request.user,
            estado=SolicitudPresupuesto.Estado.PENDIENTE,
        ).update(
            importe=form.cleaned_data["importe"],
            disponibilidad_respuesta=form.cleaned_data["disponibilidad"],
            estado=SolicitudPresupuesto.Estado.RESPONDIDA,
            respondida_en=timezone.now(),
        )
        if actualizadas != 1:
            return HttpResponseBadRequest("La solicitud ya no está pendiente.")
        return redirect("dogwalkers:bandejas")
    return render(
        request, "dogwalkers/responder.html",
        {"solicitud": solicitud, "form": form},
    )


@login_required
@require_POST
def decidir(request, pk, estado):
    solicitud = get_object_or_404(
        SolicitudPresupuesto, pk=pk, cliente=request.user
    )
    if estado not in (
        SolicitudPresupuesto.Estado.ACEPTADA, SolicitudPresupuesto.Estado.RECHAZADA
    ):
        return HttpResponseBadRequest("La decisión debe ser aceptar o rechazar.")
    actualizadas = SolicitudPresupuesto.objects.filter(
        pk=solicitud.pk, cliente=request.user,
        estado=SolicitudPresupuesto.Estado.RESPONDIDA,
    ).update(estado=estado, decidida_en=timezone.now())
    if actualizadas != 1:
        return HttpResponseBadRequest("Solo puedes decidir sobre un presupuesto respondido.")
    return redirect("dogwalkers:bandejas")

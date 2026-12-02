from django.contrib.auth.decorators import login_required, permission_required
from django.db import transaction
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import AperturaForm, MensajeForoForm, ReporteMensajeForm
from .models import CategoriaForo, Hilo, MensajeForo, ReporteMensaje


def inicio(request):
    return render(
        request, "forum/categorias.html", {"categorias": CategoriaForo.objects.all()}
    )


def detalle(request, pk):
    hilo = get_object_or_404(Hilo, pk=pk)
    return render(
        request,
        "forum/hilo.html",
        {
            "h": hilo,
            "mensajes": hilo.mensajes.filter(visibilidad="visible").order_by("pk"),
        },
    )


@login_required
@transaction.atomic
def abrir(request, pk):
    categoria = get_object_or_404(CategoriaForo, pk=pk)
    form = AperturaForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        hilo = Hilo.objects.create(
            categoria=categoria, autor=request.user, titulo=form.cleaned_data["titulo"]
        )
        MensajeForo.objects.create(
            hilo=hilo, autor=request.user, contenido=form.cleaned_data["contenido"]
        )
        return redirect("forum:detalle", pk=hilo.pk)
    return render(request, "forum/formulario.html", {"titulo": "Abrir hilo", "form": form})


@login_required
@transaction.atomic
def responder(request, pk):
    hilo = get_object_or_404(Hilo.objects.select_for_update(), pk=pk, estado="abierto")
    form = MensajeForoForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.hilo = hilo
        obj.autor = request.user
        obj.save()
        return redirect("forum:detalle", pk=pk)
    return render(request, "forum/formulario.html", {"titulo": "Responder", "form": form})


@login_required
def editar(request, pk):
    obj = get_object_or_404(
        MensajeForo,
        pk=pk,
        autor=request.user,
        visibilidad="visible",
        hilo__estado="abierto",
    )
    form = MensajeForoForm(
        request.POST if request.method == "POST" else None, instance=obj
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("forum:detalle", pk=obj.hilo_id)
    return render(
        request, "forum/formulario.html", {"titulo": "Editar mensaje", "form": form}
    )


@login_required
def reportar(request, pk):
    mensaje = get_object_or_404(MensajeForo, pk=pk, visibilidad="visible")
    form = ReporteMensajeForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.mensaje = mensaje
        obj.usuario_reporta = request.user
        obj.save()
        return redirect("forum:detalle", pk=mensaje.hilo_id)
    return render(
        request, "forum/formulario.html", {"titulo": "Reportar mensaje", "form": form}
    )


@permission_required("forum.change_reportemensaje", raise_exception=True)
def cola(request):
    return render(
        request,
        "forum/cola.html",
        {"reportes": ReporteMensaje.objects.filter(estado="pendiente")},
    )


@permission_required("forum.change_reportemensaje", raise_exception=True)
@require_POST
@transaction.atomic
def resolver(request, pk):
    obj = get_object_or_404(
        ReporteMensaje.objects.select_for_update(), pk=pk, estado="pendiente"
    )
    accion = request.POST.get("accion")
    if accion not in ("descartar", "ocultar", "cerrar"):
        return HttpResponseBadRequest("Acción desconocida.")
    if accion == "ocultar":
        MensajeForo.objects.filter(pk=obj.mensaje_id).update(visibilidad="oculto")
    if accion == "cerrar":
        Hilo.objects.filter(pk=obj.mensaje.hilo_id).update(estado="cerrado")
    obj.estado = "descartado" if accion == "descartar" else "resuelto"
    obj.moderador = request.user
    obj.fecha_resolucion = timezone.now()
    obj.save()
    return redirect("forum:cola")

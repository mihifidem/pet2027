from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import ServicioForm, ValoracionServicioForm
from .models import CategoriaServicio, FavoritoServicio, Servicio, ValoracionServicio


def inicio(request):
    servicios = Servicio.objects.filter(estado_publicacion="publicado")
    for campo in ("municipio", "provincia", "categoria__slug"):
        valor = request.GET.get(campo, "").strip()
        if valor:
            servicios = servicios.filter(**{campo + "__iexact": valor})
    propios = (
        Servicio.objects.filter(responsable=request.user)
        if request.user.is_authenticated
        else []
    )
    return render(
        request,
        "petadvisor/catalogo.html",
        {
            "servicios": servicios,
            "categorias": CategoriaServicio.objects.all(),
            "propios": propios,
        },
    )


@login_required
def editar(request, pk=None):
    servicio = (
        get_object_or_404(Servicio, pk=pk, responsable=request.user)
        if pk
        else Servicio(responsable=request.user)
    )
    form = ServicioForm(
        request.POST if request.method == "POST" else None, instance=servicio
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("petadvisor:inicio")
    return render(
        request, "formulario.html", {"form": form, "titulo": "Editar servicio"}
    )


def detalle(request, pk):
    servicio = get_object_or_404(Servicio, pk=pk, estado_publicacion="publicado")
    return render(request, "petadvisor/detalle.html", {"s": servicio})


@login_required
@require_POST
def guardar(request, pk):
    servicio = get_object_or_404(Servicio, pk=pk, estado_publicacion="publicado")
    FavoritoServicio.objects.get_or_create(servicio=servicio, usuario=request.user)
    return redirect("petadvisor:favoritos")


@login_required
def favoritos(request):
    filas = FavoritoServicio.objects.filter(
        usuario=request.user, servicio__estado_publicacion="publicado"
    )
    return render(request, "petadvisor/favoritos.html", {"filas": filas})


@login_required
def valorar(request, pk):
    servicio = get_object_or_404(Servicio, pk=pk, estado_publicacion="publicado")
    actual = ValoracionServicio.objects.filter(
        autor=request.user, servicio=servicio
    ).first()
    form = ValoracionServicioForm(
        request.POST if request.method == "POST" else None, instance=actual
    )
    if request.method == "POST" and form.is_valid():
        ValoracionServicio.objects.update_or_create(
            autor=request.user, servicio=servicio, defaults=form.cleaned_data
        )
        return redirect("petadvisor:detalle", pk=pk)
    return render(
        request, "formulario.html", {"form": form, "titulo": "Valorar servicio"}
    )

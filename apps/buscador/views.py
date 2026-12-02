from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponseBadRequest
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .alertas import catalogo
from .forms import Filtros
from .models import AlertaAnimal, BusquedaGuardada


def inicio(request):
    form = Filtros(request.GET)
    resultados = catalogo(form.cleaned_data) if form.is_valid() else catalogo({}).none()
    pagina = Paginator(resultados.order_by("pk"), 10).get_page(request.GET.get("page"))
    query = request.GET.copy()
    query.pop("page", None)
    return render(
        request,
        "buscador/catalogo.html",
        {"form": form, "pagina": pagina, "query": query.urlencode()},
    )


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

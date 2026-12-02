from django.contrib.auth.decorators import permission_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import ArticuloForm
from .models import Articulo, CategoriaArticulo


def inicio(request):
    publicados = Articulo.objects.filter(estado="publicado")
    if request.GET.get("categoria"):
        publicados = publicados.filter(categoria__slug=request.GET["categoria"])
    pendientes = (
        Articulo.objects.filter(estado="borrador")
        if request.user.has_perm("comunidad.publicar_articulo")
        else []
    )
    propios = (
        Articulo.objects.filter(autor=request.user, estado="borrador")
        if request.user.is_authenticated
        else []
    )
    return render(
        request,
        "comunidad/blog.html",
        {
            "publicados": publicados,
            "categorias": CategoriaArticulo.objects.all(),
            "propios": propios,
            "pendientes": pendientes,
        },
    )


def detalle(request, slug):
    articulo = get_object_or_404(Articulo, slug=slug, estado="publicado")
    return render(request, "comunidad/articulo.html", {"articulo": articulo})


@permission_required("comunidad.add_articulo", raise_exception=True)
def editar(request, pk=None):
    obj = (
        get_object_or_404(Articulo, pk=pk, autor=request.user, estado="borrador")
        if pk
        else Articulo(autor=request.user)
    )
    form = ArticuloForm(
        request.POST if request.method == "POST" else None, request.FILES, instance=obj
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("comunidad:inicio")
    return render(request, "comunidad/formulario.html", {"titulo": "Borrador", "form": form})


@permission_required("comunidad.publicar_articulo", raise_exception=True)
@require_POST
def publicar(request, pk):
    articulo = get_object_or_404(Articulo, pk=pk, estado="borrador")
    articulo.estado = "publicado"
    articulo.fecha_publicacion = timezone.now()
    articulo.save()
    return redirect("comunidad:detalle", slug=articulo.slug)


@permission_required("comunidad.publicar_articulo", raise_exception=True)
@require_POST
def archivar(request, pk):
    articulo = get_object_or_404(Articulo, pk=pk, estado="publicado")
    articulo.estado = "archivado"
    articulo.save(update_fields=["estado"])
    return redirect("comunidad:inicio")

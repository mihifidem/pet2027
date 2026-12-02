from apps.buscador.alertas import avisar
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models.deletion import ProtectedError
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import (
    AnimalForm, FotoAnimalForm, MiembroProtectoraForm, ProtectoraForm, RolMiembroForm
)
from .models import Animal, FotoAnimal, MiembroProtectora, Protectora


@login_required
def inicio(request):
    entidades = Protectora.objects.filter(miembros__usuario=request.user).prefetch_related(
        "animales__fotos"
    )
    return render(request, "protectora/panel.html", {"entidades": entidades})


@login_required
def editar_protectora(request, entidad):
    centro = get_object_or_404(Protectora, pk=entidad, miembros__usuario=request.user)
    form = ProtectoraForm(
        request.POST if request.method == "POST" else None, instance=centro
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("protectora:inicio")
    return render(
        request, "formulario.html", {"titulo": "Editar protectora", "form": form}
    )


@login_required
@transaction.atomic
def miembros(request, entidad):
    centro = get_object_or_404(Protectora, pk=entidad, miembros__usuario=request.user)
    form = MiembroProtectoraForm(
        request.POST if request.method == "POST" else None,
        instance=MiembroProtectora(protectora=centro),
    )
    if request.method == "POST" and form.is_valid():
        _, creado = MiembroProtectora.objects.get_or_create(
            protectora=centro,
            usuario=form.cleaned_data["usuario"],
            defaults={"rol": form.cleaned_data["rol"]},
        )
        if creado:
            return redirect("protectora:miembros", entidad=centro.pk)
        form.add_error("usuario", "Esta cuenta ya es miembro de la protectora.")
    return render(
        request,
        "protectora/miembros.html",
        {
            "centro": centro,
            "miembros": centro.miembros.select_related("usuario"),
            "form": form,
        },
    )


@login_required
def editar_miembro(request, pk):
    miembro = get_object_or_404(
        MiembroProtectora, pk=pk, protectora__miembros__usuario=request.user
    )
    form = RolMiembroForm(
        request.POST if request.method == "POST" else None, instance=miembro
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("protectora:miembros", entidad=miembro.protectora_id)
    return render(
        request, "formulario.html", {"titulo": "Editar miembro", "form": form}
    )


@login_required
@require_POST
def eliminar_miembro(request, pk):
    miembro = get_object_or_404(
        MiembroProtectora, pk=pk, protectora__miembros__usuario=request.user
    )
    miembro.delete()
    return redirect("protectora:inicio")


@login_required
@transaction.atomic
def editar(request, entidad, pk=None):
    centro = get_object_or_404(Protectora, pk=entidad, miembros__usuario=request.user)
    animal = (
        get_object_or_404(Animal, pk=pk, protectora=centro)
        if pk
        else Animal(protectora=centro)
    )
    form = AnimalForm(
        request.POST if request.method == "POST" else None, instance=animal
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("protectora:inicio")
    return render(
        request, "formulario.html", {"titulo": "Ficha del animal", "form": form}
    )


@login_required
def foto(request, pk, foto_pk=None):
    animal = get_object_or_404(
        Animal, pk=pk, protectora__miembros__usuario=request.user
    )
    imagen = (
        get_object_or_404(FotoAnimal, pk=foto_pk, animal=animal)
        if foto_pk else FotoAnimal(animal=animal)
    )
    form = FotoAnimalForm(
        request.POST if request.method == "POST" else None,
        request.FILES,
        instance=imagen,
    )
    if request.method == "POST" and form.is_valid():
        foto = form.save(commit=False)
        foto.animal = animal
        foto.save()
        return redirect("protectora:inicio")
    return render(
        request,
        "formulario.html",
        {"titulo": "Editar foto" if foto_pk else "Añadir foto", "form": form},
    )


@login_required
@require_POST
def eliminar_foto(request, pk):
    imagen = get_object_or_404(
        FotoAnimal, pk=pk, animal__protectora__miembros__usuario=request.user
    )
    imagen.delete()
    return redirect("protectora:inicio")


@login_required
@require_POST
def eliminar_animal(request, pk):
    animal = get_object_or_404(
        Animal, pk=pk, protectora__miembros__usuario=request.user
    )
    try:
        animal.delete()
    except ProtectedError:
        return HttpResponseBadRequest(
            "No se puede eliminar el animal porque tiene adopciones o informes asociados."
        )
    return redirect("protectora:inicio")


@login_required
@require_POST
@transaction.atomic
def publicar(request, pk):
    animal = get_object_or_404(
        Animal, pk=pk, protectora__miembros__usuario=request.user
    )
    animal.estado_publicacion = "publicado"
    animal.save(update_fields=["estado_publicacion"])
    avisar(animal)
    return redirect("protectora:detalle", pk=pk)


def detalle(request, pk):
    animal = get_object_or_404(Animal, pk=pk, estado_publicacion="publicado")
    return render(request, "protectora/detalle.html", {"animal": animal})

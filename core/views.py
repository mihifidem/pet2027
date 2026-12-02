from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import PerfilForm, RegistroForm


def registro(request):
    form = RegistroForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("login")
    return render(request, "formulario.html", {"form": form, "titulo": "Crear cuenta"})


@login_required
def perfil(request):
    form = PerfilForm(
        request.POST if request.method == "POST" else None,
        instance=request.user,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("perfil")
    return render(request, "formulario.html", {"titulo": "Mi perfil", "form": form})

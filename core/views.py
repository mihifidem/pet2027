from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render
from django.urls import reverse

from .forms import PerfilForm, RegistroForm


class LoginPETView(LoginView):
    def get_success_url(self):
        user = self.request.user
        if not user.first_name.strip() or not user.last_name.strip():
            return reverse("perfil")
        return reverse("portada")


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
        return redirect("portada")
    return render(request, "formulario.html", {"titulo": "Mi perfil", "form": form})

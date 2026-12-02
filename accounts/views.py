from django.shortcuts import redirect, render
from .forms import RegistroForm


def register(request):
    form = RegistroForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("accounts:login")
    return render(request, "accounts/register.html", {"form": form})
from django.views.generic import TemplateView

class ProfileView(TemplateView):
    template_name = "accounts/profile.html" 
    
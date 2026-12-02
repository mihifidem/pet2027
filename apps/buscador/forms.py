from django import forms
from apps.protectora.models import Animal


class Filtros(forms.Form):
    especie = forms.ChoiceField(
        choices=[("", "Todas"), *Animal.Especie.choices], required=False
    )
    tamano = forms.ChoiceField(
        choices=[("", "Todos"), *Animal.Tamano.choices], required=False
    )
    provincia = forms.CharField(max_length=120, required=False)

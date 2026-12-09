from django import forms
from apps.protectora.models import Animal
from apps.protectora.especies import opciones_especie


def opciones_filtro_especie():
    return [("", "Todas"), *opciones_especie()]


class Filtros(forms.Form):
    especie = forms.ChoiceField(
        choices=opciones_filtro_especie, required=False
    )
    tamano = forms.ChoiceField(
        choices=[("", "Todos"), *Animal.Tamano.choices], required=False
    )
    provincia = forms.CharField(max_length=120, required=False)

from django import forms
from apps.protectora.models import Animal
from apps.protectora.especies import opciones_especie


def opciones_filtro_especie():
    return [("", "Todas"), *opciones_especie()]


class Filtros(forms.Form):
    especie = forms.ChoiceField(
        choices=opciones_filtro_especie, required=False
    )
    sexo = forms.ChoiceField(
        label="Sexo",
        choices=[("", "Todos"), (Animal.Sexo.MACHO, "Macho"), (Animal.Sexo.HEMBRA, "Hembra")],
        required=False,
    )
    tamano = forms.ChoiceField(
        label="Tamaño",
        choices=[("", "Todos"), *Animal.Tamano.choices], required=False
    )
    provincia = forms.CharField(
        label="Provincia", max_length=120, required=False,
        widget=forms.TextInput(attrs={"placeholder": "Ej.: Sevilla"}),
    )
    raza = forms.CharField(
        label="Raza", max_length=120, required=False,
        widget=forms.TextInput(attrs={"placeholder": "Ej.: mestizo, pastor alemán"}),
    )
    edad_min = forms.IntegerField(
        label="Edad mínima (años)", required=False, min_value=0, max_value=40,
    )
    edad_max = forms.IntegerField(
        label="Edad máxima (años)", required=False, min_value=0, max_value=40,
    )

    compatibilidad_ninos = forms.BooleanField(
        label="Apto para niños",
        required=False,
    )
    compatibilidad_animales = forms.BooleanField(
        label="Apto con mascotas", required=False,
    )

    def clean(self):
        cleaned_data = super().clean()
        edad_min = cleaned_data.get("edad_min")
        edad_max = cleaned_data.get("edad_max")
        if edad_min is not None and edad_max is not None and edad_min > edad_max:
            self.add_error("edad_max", "La edad máxima debe ser igual o mayor que la mínima.")
        return cleaned_data

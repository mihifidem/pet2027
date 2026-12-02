from django import forms

from .models import Articulo


class ArticuloForm(forms.ModelForm):
    class Meta:
        model = Articulo
        fields = ["categoria", "titulo", "slug", "resumen", "contenido", "imagen"]

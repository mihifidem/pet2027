from django import forms

from .models import Servicio, ValoracionServicio


class ServicioForm(forms.ModelForm):
    class Meta:
        model = Servicio
        fields = [
            "categoria",
            "nombre",
            "descripcion",
            "municipio",
            "provincia",
            "contacto_publico",
            "estado_publicacion",
        ]


class ValoracionServicioForm(forms.ModelForm):
    class Meta:
        model = ValoracionServicio
        fields = ["puntuacion", "comentario"]

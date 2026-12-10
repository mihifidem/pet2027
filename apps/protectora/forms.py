from django import forms
from django.contrib.auth import get_user_model

from .models import Animal, FotoAnimal, MiembroProtectora, Protectora


class ProtectoraForm(forms.ModelForm):
    class Meta:
        model = Protectora
        fields = [
            "nombre", "descripcion", "localidad", "provincia", "contacto_publico"
        ]


class MiembroProtectoraForm(forms.ModelForm):
    usuario = forms.CharField(label="Nombre de usuario")

    class Meta:
        model = MiembroProtectora
        fields = ["usuario", "rol"]

    def clean_usuario(self):
        try:
            return get_user_model().objects.get(username=self.cleaned_data["usuario"])
        except get_user_model().DoesNotExist:
            raise forms.ValidationError("No existe una cuenta con ese nombre.")


class RolMiembroForm(forms.ModelForm):
    class Meta:
        model = MiembroProtectora
        fields = ["rol"]


class AnimalForm(forms.ModelForm):
    class Meta:
        model = Animal
        fields = [
            "nombre",
            "especie",
            "tamano",
            "descripcion",
            "sexo",
            "raza",
            "fecha_nacimiento_estimada",
            "compatibilidad_ninos",
            "compatibilidad_animales",
        ]


class FotoAnimalForm(forms.ModelForm):
    class Meta:
        model = FotoAnimal
        fields = ["imagen", "texto_alternativo", "orden"]

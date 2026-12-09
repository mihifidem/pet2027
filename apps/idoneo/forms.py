from django import forms

from apps.protectora.models import Animal


class CuestionarioForm(forms.Form):
    vivienda = forms.CharField(label="Vivienda", max_length=250, widget=forms.Textarea)
    horarios = forms.CharField(label="Horarios", max_length=250, widget=forms.Textarea)
    experiencia = forms.CharField(label="Experiencia", max_length=250, widget=forms.Textarea)
    convivencia = forms.CharField(label="Convivencia", max_length=250, widget=forms.Textarea)


class EvaluacionForm(forms.Form):
    manejo = forms.CharField(label="Manejo y comportamiento", max_length=250, widget=forms.Textarea)
    convivencia = forms.CharField(label="Convivencia", max_length=250, widget=forms.Textarea)
    necesidades = forms.CharField(label="Necesidades", max_length=250, widget=forms.Textarea)
    compatibilidad_ninos = forms.ChoiceField(
        label="Compatibilidad con niños", choices=Animal.Compatibilidad.choices,
        required=False, initial=Animal.Compatibilidad.SIN_EVALUAR,
    )
    compatibilidad_animales = forms.ChoiceField(
        label="Compatibilidad con otros animales", choices=Animal.Compatibilidad.choices,
        required=False, initial=Animal.Compatibilidad.SIN_EVALUAR,
    )


class RevisionForm(forms.Form):
    observaciones = forms.CharField(
        label="Observaciones de la revisión", max_length=2000, widget=forms.Textarea
    )
    confirmar = forms.BooleanField(label="Confirmo que he revisado las entradas y el informe")

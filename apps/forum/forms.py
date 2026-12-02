from django import forms

from .models import MensajeForo, ReporteMensaje


class MensajeForoForm(forms.ModelForm):
    class Meta:
        model = MensajeForo
        fields = ["contenido"]


class ReporteMensajeForm(forms.ModelForm):
    class Meta:
        model = ReporteMensaje
        fields = ["motivo"]


class AperturaForm(forms.Form):
    titulo = forms.CharField(max_length=200)
    contenido = forms.CharField(widget=forms.Textarea)

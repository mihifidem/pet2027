from django import forms


class CuestionarioForm(forms.Form):
    vivienda = forms.CharField(max_length=250)
    horarios = forms.CharField(max_length=250)
    experiencia = forms.CharField(max_length=250)
    convivencia = forms.CharField(max_length=250)


class EvaluacionForm(forms.Form):
    manejo = forms.CharField(max_length=250)
    convivencia = forms.CharField(max_length=250)
    necesidades = forms.CharField(max_length=250)

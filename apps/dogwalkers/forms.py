from decimal import Decimal

from django import forms
from django.db.models import Q

from apps.petadvisor.models import Servicio

from .models import AnuncioPaseo, CATEGORIA_PASEO, PerfilPaseador, SolicitudPresupuesto


class PerfilPaseadorForm(forms.ModelForm):
    class Meta:
        model = PerfilPaseador
        fields = ["presentacion", "experiencia"]


class AnuncioPaseoForm(forms.ModelForm):
    class Meta:
        model = AnuncioPaseo
        fields = [
            "servicio", "zona_cobertura", "disponibilidad", "tarifa_orientativa", "activo"
        ]

    def __init__(self, *args, usuario, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["servicio"].queryset = Servicio.objects.filter(
            responsable=usuario, categoria__slug=CATEGORIA_PASEO
        ).filter(
            Q(anuncio_paseo__isnull=True) | Q(anuncio_paseo__pk=self.instance.pk)
        )


class SolicitudPresupuestoForm(forms.ModelForm):
    class Meta:
        model = SolicitudPresupuesto
        fields = [
            "zona", "horario_pedido", "duracion_minutos", "numero_animales", "mensaje"
        ]


class RespuestaPresupuestoForm(forms.Form):
    importe = forms.DecimalField(
        label="Precio total (EUR)", max_digits=10, decimal_places=2,
        min_value=Decimal("0.00"),
    )
    disponibilidad = forms.CharField(
        label="Disponibilidad y condiciones", widget=forms.Textarea
    )

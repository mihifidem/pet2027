from django import forms

from apps.protectora.models import Animal

from .catalogo import formularios_por_especie, validar_formulario


class CuestionarioForm(forms.Form):
    # Las entradas históricas sin plantilla conservan sus cuatro preguntas.
    vivienda = forms.CharField(label="Vivienda", max_length=250, widget=forms.Textarea)
    horarios = forms.CharField(label="Horarios", max_length=250, widget=forms.Textarea)
    experiencia = forms.CharField(label="Experiencia", max_length=250, widget=forms.Textarea)
    convivencia = forms.CharField(label="Convivencia", max_length=250, widget=forms.Textarea)

    def __init__(self, *args, formulario=None, version_asignacion="", **kwargs):
        super().__init__(*args, **kwargs)
        self.version_esperada = version_asignacion
        if formulario:
            validar_formulario(formulario)
            self.fields.clear()
            for pregunta in formulario["preguntas"]:
                opciones = {
                    "label": pregunta["etiqueta"],
                    "required": pregunta["obligatoria"],
                    "help_text": pregunta.get("ayuda", ""),
                }
                if pregunta["tipo"] == "texto":
                    campo = forms.CharField(max_length=pregunta["max_longitud"], widget=forms.Textarea, **opciones)
                elif pregunta["tipo"] == "numero":
                    campo = forms.IntegerField(min_value=pregunta["minimo"], max_value=pregunta["maximo"], **opciones)
                else:
                    campo = forms.ChoiceField(choices=[("", "Selecciona una opción"), *[
                        (opcion["valor"], opcion["etiqueta"]) for opcion in pregunta["opciones"]
                    ]], **opciones)
                self.fields[pregunta["id"]] = campo
            self.fields["version_asignacion"] = forms.CharField(
                initial=version_asignacion, widget=forms.HiddenInput,
            )

    def clean(self):
        datos = super().clean()
        if "version_asignacion" in self.fields:
            version = datos.pop("version_asignacion", None)
            if version != self.version_esperada:
                raise forms.ValidationError("La protectora ha cambiado el formulario. Recarga la página antes de responder.")
        return datos


class AsignacionFormularioForm(forms.Form):
    formulario_id = forms.ChoiceField(label="Formulario y dificultad", widget=forms.RadioSelect)

    def __init__(self, *args, especie, previo=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.formularios = {f["id"]: f for f in formularios_por_especie(especie)}
        self.fields["formulario_id"].choices = [
            (f["id"], f'{f["nombre"]} · Nivel {f["nivel"]} ({f["dificultad"]}) · {len(f["preguntas"])} preguntas')
            for f in self.formularios.values()
        ]
        if previo:
            self.initial["formulario_id"] = previo.formulario.get("id", "")
        if previo and previo.completado:
            self.fields["confirmar_reasignacion"] = forms.BooleanField(
                required=False,
                label="Si cambio el formulario, guardar las respuestas anteriores en el historial y solicitar nuevas respuestas",
            )

    def clean(self):
        datos = super().clean()
        if datos.get("formulario_id"):
            datos["formulario"] = self.formularios[datos["formulario_id"]]
        return datos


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

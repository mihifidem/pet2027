from copy import deepcopy

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.adopciones.models import SolicitudAdopcion

from .catalogo import validar_formulario
from .forms import CuestionarioForm
from .models import CuestionarioAdoptante, InformeIdoneidad


@transaction.atomic
def asignar_formulario(solicitud, formulario, usuario, confirmar_reasignacion=False):
    solicitud = SolicitudAdopcion.objects.select_for_update().select_related("animal").get(pk=solicitud.pk)
    if not solicitud.animal.protectora.miembros.filter(usuario=usuario).exists():
        raise ValidationError("Solo un miembro de esta protectora puede asignar el formulario.")
    validar_formulario(formulario)
    if formulario["especie"] != solicitud.animal.especie:
        raise ValidationError("El formulario debe corresponder a la especie del animal solicitado.")
    cuestionario, _ = CuestionarioAdoptante.objects.get_or_create(solicitud=solicitud)
    if cuestionario.formulario == formulario:
        return cuestionario
    if cuestionario.completado and not confirmar_reasignacion:
        raise ValidationError("Confirma el cambio de formulario para archivar las respuestas anteriores.")
    if cuestionario.formulario or cuestionario.respuestas:
        cuestionario.historial.append({
            "formulario": deepcopy(cuestionario.formulario),
            "respuestas": deepcopy(cuestionario.respuestas),
            "fecha_envio": cuestionario.fecha_envio.isoformat() if cuestionario.fecha_envio else None,
            "fecha_asignacion": cuestionario.version_asignacion or None,
            "asignado_por_id": cuestionario.asignado_por_id,
        })
    cuestionario.formulario = deepcopy(formulario)
    cuestionario.asignado_por = usuario
    cuestionario.fecha_asignacion = timezone.now()
    cuestionario.respuestas = {}
    cuestionario.fecha_envio = None
    cuestionario.save()
    return cuestionario


def validar_cuestionario(solicitud, cuestionario):
    if cuestionario.solicitud_id != solicitud.id:
        raise ValidationError(
            "El cuestionario no corresponde a la solicitud"
        )
    if not cuestionario.completado:
        raise ValidationError("El adoptante todavía no ha completado el formulario asignado.")
    if cuestionario.formulario:
        if cuestionario.formulario["especie"] != solicitud.animal.especie:
            raise ValidationError("La especie del formulario no coincide con la del animal.")
        form = CuestionarioForm(
            {**cuestionario.respuestas, "version_asignacion": cuestionario.version_asignacion},
            formulario=cuestionario.formulario,
            version_asignacion=cuestionario.version_asignacion,
        )
        if not form.is_valid():
            raise ValidationError("Las respuestas del formulario están incompletas o no son válidas.")


def validar_evaluacion(solicitud, evaluacion):
    if solicitud.animal_id != evaluacion.animal_id:
        raise ValidationError(
            "La evaluación no corresponde al animal solicitado"
        )


def preparar_datos(solicitud, cuestionario, evaluacion):
    # Guardo una copia para poder explicar qué entradas vio el generador.
    return {
        "solicitud_id": solicitud.id,
        "cuestionario": deepcopy(cuestionario.respuestas),
        "formulario": deepcopy(cuestionario.formulario),
        "evaluacion": {
            **evaluacion.observaciones,
            "animal_id": evaluacion.animal_id,
            "compatibilidad_ninos": evaluacion.compatibilidad_ninos,
            "compatibilidad_animales": evaluacion.compatibilidad_animales,
        },
    }


def generar_informe(solicitud, cuestionario, evaluacion):
    validar_cuestionario(solicitud, cuestionario)
    validar_evaluacion(solicitud, evaluacion)
    datos = preparar_datos(solicitud, cuestionario, evaluacion)
    resultado = {
        "origen": "Ejercicio de aula",
        "horario_declarado": datos["cuestionario"].get("horarios", ""),
        "necesidades_observadas": datos["evaluacion"].get("necesidades", ""),
        "pregunta": "¿Cómo se atenderían estas necesidades durante ese horario?",
    }
    if datos["formulario"]:
        resultado["formulario"] = {
            clave: datos["formulario"][clave]
            for clave in ("id", "version", "especie", "nombre", "nivel", "dificultad")
        }
    return InformeIdoneidad.objects.create(
        solicitud=solicitud,
        cuestionario=cuestionario,
        evaluacion=evaluacion,
        snapshot_cuestionario=datos["cuestionario"],
        snapshot_formulario=datos["formulario"],
        snapshot_evaluacion=datos["evaluacion"],
        resultado_estructurado=resultado,
        estado=InformeIdoneidad.EstadoInforme.GENERADO,
    )

from django.core.exceptions import ValidationError

from .models import InformeIdoneidad


def validar_cuestionario(solicitud, cuestionario):
    if cuestionario.solicitud_id != solicitud.id:
        raise ValidationError(
            "El cuestionario no corresponde a la solicitud"
        )


def validar_evaluacion(solicitud, evaluacion):
    if solicitud.animal_id != evaluacion.animal_id:
        raise ValidationError(
            "La evaluación no corresponde al animal solicitado"
        )


def preparar_datos(solicitud, cuestionario, evaluacion):
    # Guardo una copia para poder explicar qué entradas vio el generador.
    return {
        "solicitud_id": solicitud.id,
        "cuestionario": dict(cuestionario.respuestas),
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
    return InformeIdoneidad.objects.create(
        solicitud=solicitud,
        cuestionario=cuestionario,
        evaluacion=evaluacion,
        snapshot_cuestionario=datos["cuestionario"],
        snapshot_evaluacion=datos["evaluacion"],
        resultado_estructurado=resultado,
        estado=InformeIdoneidad.EstadoInforme.GENERADO,
    )

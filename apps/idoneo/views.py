from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from apps.adopciones.models import SolicitudAdopcion
from apps.protectora.especies import opciones_especie

from .catalogo import catalogo_especies, formularios_por_especie
from .forms import AsignacionFormularioForm, CuestionarioForm, EvaluacionForm, RevisionForm
from .models import CuestionarioAdoptante, EvaluacionComportamiento, InformeIdoneidad
from .services import asignar_formulario, generar_informe


@login_required
@require_http_methods(["GET"])
def home_app(request):
    mias = SolicitudAdopcion.objects.filter(solicitante=request.user).select_related(
        "animal", "cuestionario_idoneidad"
    )
    gestion = (
        SolicitudAdopcion.objects.filter(animal__protectora__miembros__usuario=request.user)
        .select_related("animal", "solicitante", "cuestionario_idoneidad")
        .prefetch_related("animal__evaluaciones_comportamiento", "informes_idoneidad__revisor")
        .distinct()
    )
    return render(request, "idoneo/idoneo_app.html", {"mias": mias, "gestion": gestion})


@login_required
@require_http_methods(["GET"])
def especies(request, especie=None):
    nombres = dict(opciones_especie())
    if especie is not None and especie not in nombres:
        raise Http404("Especie no disponible")
    return render(request, "idoneo/especies.html", {
        "especies": catalogo_especies() if especie is None else [],
        "especie": nombres.get(especie),
        "formularios": formularios_por_especie(especie) if especie else [],
    })


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def asignar(request, pk):
    solicitud = get_object_or_404(
        SolicitudAdopcion.objects.select_for_update().select_related("animal", "solicitante"),
        pk=pk, animal__protectora__miembros__usuario=request.user,
    )
    previo = CuestionarioAdoptante.objects.filter(solicitud=solicitud).first()
    form = AsignacionFormularioForm(
        request.POST if request.method == "POST" else None,
        especie=solicitud.animal.especie, previo=previo,
    )
    if request.method == "POST" and form.is_valid():
        try:
            asignar_formulario(
                solicitud, form.cleaned_data["formulario"], request.user,
                confirmar_reasignacion=form.cleaned_data.get("confirmar_reasignacion", False),
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, "Formulario asignado. El solicitante ya puede responderlo.")
            return redirect("idoneidad:home")
    return render(request, "idoneo/asignar.html", {
        "solicitud": solicitud, "previo": previo, "form": form,
        "formularios": list(form.formularios.values()),
    })


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def cuestionario(request, pk):
    solicitud = get_object_or_404(
        SolicitudAdopcion.objects.select_for_update().select_related("animal"),
        pk=pk, solicitante=request.user,
    )
    previo = CuestionarioAdoptante.objects.filter(solicitud=solicitud).first()
    if previo is None:
        return render(request, "idoneo/error.html", {
            "error": "La protectora todavía no te ha asignado un formulario de idoneidad. Podrás responderlo cuando elija el nivel adecuado.",
        }, status=400 if request.method == "POST" else 200)
    if previo.formulario and previo.formulario["especie"] != solicitud.animal.especie:
        return render(request, "idoneo/error.html", {
            "error": "La especie del animal ha cambiado. La protectora debe asignar un formulario de su especie actual.",
        }, status=400)
    form = CuestionarioForm(
        request.POST if request.method == "POST" else None,
        initial=previo.respuestas,
        formulario=previo.formulario,
        version_asignacion=previo.version_asignacion,
    )
    if request.method == "POST" and form.is_valid():
        previo.respuestas = form.cleaned_data
        previo.fecha_envio = timezone.now()
        previo.save(update_fields=["respuestas", "fecha_envio"])
        messages.success(request, "Cuestionario guardado.")
        return redirect("idoneidad:home")
    return render(request, "idoneo/formulario.html", {
        "titulo": f"Cuestionario de la solicitud #{solicitud.pk}",
        "form": form,
        "boton": "Guardar cuestionario",
        "formulario": previo.formulario,
    })


@login_required
@require_http_methods(["GET", "POST"])
def evaluar(request, pk):
    solicitud = get_object_or_404(
        SolicitudAdopcion, pk=pk, animal__protectora__miembros__usuario=request.user
    )
    form = EvaluacionForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        datos = form.cleaned_data
        EvaluacionComportamiento.objects.create(
            animal=solicitud.animal,
            evaluador=request.user,
            observaciones={
                "manejo": datos["manejo"],
                "convivencia": datos["convivencia"],
                "necesidades": datos["necesidades"],
            },
            compatibilidad_ninos=datos["compatibilidad_ninos"] or "sin_evaluar",
            compatibilidad_animales=datos["compatibilidad_animales"] or "sin_evaluar",
        )
        messages.success(request, "Evaluación guardada.")
        return redirect("idoneidad:home")
    return render(request, "idoneo/formulario.html", {
        "titulo": f"Evaluar a {solicitud.animal.nombre}",
        "form": form,
        "boton": "Guardar evaluación",
    })


@login_required
@require_POST
@transaction.atomic
def generar(request, pk):
    solicitud = get_object_or_404(
        SolicitudAdopcion.objects.select_for_update(),
        pk=pk, animal__protectora__miembros__usuario=request.user,
    )
    cuestionario = CuestionarioAdoptante.objects.filter(solicitud=solicitud).first()
    evaluacion = (
        EvaluacionComportamiento.objects.filter(animal=solicitud.animal)
        .order_by("-fecha", "-pk")
        .first()
    )
    if not cuestionario or not cuestionario.completado or not evaluacion:
        return render(request, "idoneo/error.html", {
            "error": "Falta el cuestionario del adoptante o la evaluación de la protectora.",
        }, status=400)
    try:
        generar_informe(solicitud, cuestionario, evaluacion)
    except ValidationError as error:
        return render(request, "idoneo/error.html", {"error": " ".join(error.messages)}, status=400)
    messages.success(request, "Informe generado. Queda pendiente la revisión humana.")
    return redirect("idoneidad:home")


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def revisar(request, pk):
    informe = get_object_or_404(
        InformeIdoneidad.objects.select_for_update(),
        pk=pk,
        solicitud__animal__protectora__miembros__usuario=request.user,
    )
    if informe.estado != InformeIdoneidad.EstadoInforme.GENERADO:
        return HttpResponseBadRequest("Solo se puede revisar un informe generado sin revisar.")
    form = RevisionForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        informe.estado = InformeIdoneidad.EstadoInforme.REVISADO
        informe.revisor = request.user
        informe.fecha_revision = timezone.now()
        informe.observaciones_revision = form.cleaned_data["observaciones"]
        informe.save(update_fields=["estado", "revisor", "fecha_revision", "observaciones_revision"])
        messages.success(request, "Revisión guardada. La solicitud conserva su estado.")
        return redirect("idoneidad:home")
    return render(request, "idoneo/formulario.html", {
        "titulo": f"Revisar el informe #{informe.pk}",
        "form": form,
        "boton": "Guardar revisión",
        "informe": informe,
    })

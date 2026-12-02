from apps.adopciones.models import SolicitudAdopcion
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import CuestionarioForm, EvaluacionForm
from .models import CuestionarioAdoptante, EvaluacionComportamiento, InformeIdoneidad


@login_required
def inicio(request):
    mias = SolicitudAdopcion.objects.filter(solicitante=request.user)
    gestion = SolicitudAdopcion.objects.filter(
        animal__protectora__miembros__usuario=request.user
    )
    return render(request, "idoneidad/panel.html", {"mias": mias, "gestion": gestion})


@login_required
def cuestionario(request, pk):
    s = get_object_or_404(SolicitudAdopcion, pk=pk, solicitante=request.user)
    previo = CuestionarioAdoptante.objects.filter(solicitud=s).first()
    form = CuestionarioForm(
        request.POST if request.method == "POST" else None,
        initial=previo.respuestas if previo else {},
    )
    if request.method == "POST" and form.is_valid():
        CuestionarioAdoptante.objects.update_or_create(
            solicitud=s, defaults={"respuestas": form.cleaned_data}
        )
        return redirect("idoneidad:inicio")
    return render(
        request,
        "formulario.html",
        {"titulo": "Cuestionario de convivencia", "form": form},
    )


@login_required
def evaluar(request, pk):
    s = get_object_or_404(
        SolicitudAdopcion, pk=pk, animal__protectora__miembros__usuario=request.user
    )
    form = EvaluacionForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        EvaluacionComportamiento.objects.create(
            animal=s.animal, evaluador=request.user, observaciones=form.cleaned_data
        )
        return redirect("idoneidad:inicio")
    return render(
        request, "formulario.html", {"titulo": f"Evaluar a {s.animal}", "form": form}
    )


@login_required
@require_POST
@transaction.atomic
def generar(request, pk):
    s = get_object_or_404(
        SolicitudAdopcion, pk=pk, animal__protectora__miembros__usuario=request.user
    )
    c = CuestionarioAdoptante.objects.filter(solicitud=s).first()
    e = (
        EvaluacionComportamiento.objects.filter(animal=s.animal)
        .order_by("-fecha", "-pk")
        .first()
    )
    if not c or not e:
        return HttpResponseBadRequest("Falta el cuestionario o la evaluación.")
    resultado = {
        "origen": "Ejercicio de aula",
        "horario_declarado": c.respuestas.get("horarios"),
        "necesidades_observadas": e.observaciones.get("necesidades"),
        "pregunta": "¿Cómo se atenderían estas necesidades durante ese horario?",
    }
    InformeIdoneidad.objects.create(
        solicitud=s,
        cuestionario=c,
        evaluacion=e,
        snapshot_cuestionario=c.respuestas,
        snapshot_evaluacion=e.observaciones,
        resultado_estructurado=resultado,
        estado="generado",
    )
    return redirect("idoneidad:inicio")

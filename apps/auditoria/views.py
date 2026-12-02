from django.contrib.admin.models import LogEntry
from django.contrib.auth.decorators import permission_required
from django.core.paginator import Paginator
from django.shortcuts import render


@permission_required("admin.view_logentry", raise_exception=True)
def inicio(request):
    entradas = LogEntry.objects.select_related("user", "content_type").order_by("-action_time", "-pk")
    pagina = Paginator(entradas, 30).get_page(request.GET.get("page"))
    return render(request, "auditoria/inicio.html", {"pagina": pagina})

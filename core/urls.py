from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path
from django.views.generic import TemplateView

from .views import LoginPETView, perfil, registro

urlpatterns = [
    path(
        "home/",
        TemplateView.as_view(
            template_name="portada.html",
            extra_context={"apps_pet": settings.APPS_PET},
        ),
        name="portada",
    ),
    path("accounts/login/", LoginPETView.as_view(), name="login"),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("apps.buscador.urls", namespace="buscador_raiz")),
    path("accounts/perfil/", perfil, name="perfil"),
    path("registro/", registro, name="registro"),
]
for app in settings.APPS_PET[1:]:
    modulo = "apps." + app
    urlpatterns.append(path(app + "/", include(modulo + ".urls")))
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

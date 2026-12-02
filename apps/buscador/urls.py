from django.urls import path

from . import views

app_name = "buscador"
urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("guardar/", views.guardar, name="guardar"),
    path("avisos/", views.avisos, name="avisos"),
]

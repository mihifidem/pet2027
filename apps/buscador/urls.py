from django.urls import path

from . import views

app_name = "buscador"
urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("mapa/", views.mapa, name="mapa"),
    path("mapa/ubicacion/<int:pk>/", views.ubicacion, name="ubicacion"),
    path("guardar/", views.guardar, name="guardar"),
    path("avisos/", views.avisos, name="avisos"),
]

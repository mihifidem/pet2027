from django.urls import path

from . import views

app_name = "comunidad"
urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("nuevo/", views.editar, name="editar"),
    path("editar/<int:pk>/", views.editar, name="editar"),
    path("publicar/<int:pk>/", views.publicar, name="publicar"),
    path("archivar/<int:pk>/", views.archivar, name="archivar"),
    path("articulo/<slug:slug>/", views.detalle, name="detalle"),
]

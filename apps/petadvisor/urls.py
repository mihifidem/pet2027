from django.urls import path

from . import views

app_name = "petadvisor"
urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("alta/", views.editar, name="editar"),
    path("<int:pk>/editar/", views.editar, name="editar"),
    path("<int:pk>/", views.detalle, name="detalle"),
    path("<int:pk>/guardar/", views.guardar, name="guardar"),
    path("favoritos/", views.favoritos, name="favoritos"),
    path("<int:pk>/valorar/", views.valorar, name="valorar"),
]

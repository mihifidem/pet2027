from django.urls import path

from . import views

app_name = "adopciones"
urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("protectora/<int:entidad>/", views.inicio, name="solicitudes_protectora"),
    path("solicitar/<int:pk>/", views.solicitar, name="solicitar"),
    path("<int:pk>/estado/<str:estado>/", views.cambiar, name="cambiar"),
    path("<int:pk>/formalizar/", views.formalizar, name="formalizar"),
]

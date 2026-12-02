from django.urls import path

from . import views

app_name = "idoneidad"
urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("<int:pk>/cuestionario/", views.cuestionario, name="cuestionario"),
    path("<int:pk>/evaluar/", views.evaluar, name="evaluar"),
    path("<int:pk>/generar/", views.generar, name="generar"),
]

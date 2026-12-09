from django.urls import path

from . import views

app_name = "idoneidad"
urlpatterns = [
    path("", views.home_app, name="inicio"),
    path("", views.home_app, name="home"),
    path("especies/", views.especies, name="especies"),
    path("especies/<slug:especie>/", views.especies, name="formularios_especie"),
    path("<int:pk>/asignar/", views.asignar, name="asignar"),
    path("<int:pk>/cuestionario/", views.cuestionario, name="cuestionario"),
    path("<int:pk>/evaluar/", views.evaluar, name="evaluar"),
    path("<int:pk>/generar/", views.generar, name="generar"),
    path("informes/<int:pk>/revisar/", views.revisar, name="revisar"),
]

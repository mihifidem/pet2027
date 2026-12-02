from django.urls import path

from . import views


app_name = "dogwalkers"
urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("perfil/", views.perfil, name="perfil"),
    path("anuncio/alta/", views.anuncio, name="anuncio"),
    path("anuncio/<int:pk>/editar/", views.anuncio, name="anuncio"),
    path("anuncio/<int:pk>/", views.detalle, name="detalle"),
    path("anuncio/<int:pk>/pedir/", views.pedir, name="pedir"),
    path("bandejas/", views.bandejas, name="bandejas"),
    path("presupuesto/<int:pk>/responder/", views.responder, name="responder"),
    path("presupuesto/<int:pk>/<str:estado>/", views.decidir, name="decidir"),
]

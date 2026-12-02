from django.urls import path

from . import views

app_name = "forum"
urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("hilo/<int:pk>/", views.detalle, name="detalle"),
    path("abrir/<int:pk>/", views.abrir, name="abrir"),
    path("responder/<int:pk>/", views.responder, name="responder"),
    path("editar/<int:pk>/", views.editar, name="editar"),
    path("reportar/<int:pk>/", views.reportar, name="reportar"),
    path("moderacion/", views.cola, name="cola"),
    path("resolver/<int:pk>/", views.resolver, name="resolver"),
]

from django.urls import path

from . import views

app_name = "protectora"
urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("<int:entidad>/datos/", views.editar_protectora, name="editar_protectora"),
    path("<int:entidad>/miembros/", views.miembros, name="miembros"),
    path("miembro/<int:pk>/editar/", views.editar_miembro, name="editar_miembro"),
    path("miembro/<int:pk>/eliminar/", views.eliminar_miembro, name="eliminar_miembro"),
    path("<int:entidad>/alta/", views.editar, name="editar"),
    path("<int:entidad>/editar/<int:pk>/", views.editar, name="editar"),
    path("<int:pk>/foto/", views.foto, name="foto"),
    path("<int:pk>/foto/<int:foto_pk>/editar/", views.foto, name="editar_foto"),
    path("foto/<int:pk>/eliminar/", views.eliminar_foto, name="eliminar_foto"),
    path("<int:pk>/eliminar/", views.eliminar_animal, name="eliminar_animal"),
    path("<int:pk>/publicar/", views.publicar, name="publicar"),
    path("ficha/<int:pk>/", views.detalle, name="detalle"),
]

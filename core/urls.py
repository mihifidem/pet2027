#rutas
from django.urls import path, include
from . import views
app_name = 'core'
urlpatterns = [
    #ruta principal


]

# Nota: Asegúrate de que en tus plantillas uses {% url 'core:detalle_libro' id=libro.pk %} para generar los enlaces correctamente.
from django.urls import path
from .views import inicio

app_name = "auditoria"
urlpatterns = [path("", inicio, name="inicio")]

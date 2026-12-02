from django.db import models
from django.contrib.auth.models import AbstractUser



class User(AbstractUser):
    REQUIRED_FIELDS = ["email", "telefono", "fecha_nacimiento", "ciudad"]

    telefono = models.CharField(max_length=15)
    fecha_nacimiento = models.DateField()   
    ciudad = models.CharField(max_length=100)
# Create your models here.

from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.adopciones.models import SolicitudAdopcion
from apps.protectora.models import Animal, MiembroProtectora, Protectora


class Command(BaseCommand):
    help = "Crea datos ficticios para practicar el recorrido de Idóneo."

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        usuarios = {}
        for nombre in ["idoneo_adoptante", "idoneo_centro", "idoneo_otrocentro"]:
            usuario, creado = User.objects.get_or_create(
                username=nombre,
                defaults={
                    "password": make_password("Aula-PET-16"),
                    "fecha_nacimiento": date(1998, 1, 1),
                    "telefono": "600000000",
                    "ciudad": "Madrid",
                },
            )
            usuarios[nombre] = usuario
            if creado:
                self.stdout.write(f"Cuenta creada: {nombre} / Aula-PET-16")

        protectoras = []
        for nombre, cuenta in [
            ("Huellas de prueba Idóneo", "idoneo_centro"),
            ("Patitas de prueba Idóneo", "idoneo_otrocentro"),
        ]:
            protectora, _ = Protectora.objects.get_or_create(
                nombre=nombre,
                defaults={
                    "localidad": "Madrid", "provincia": "Madrid",
                    "contacto_publico": "pruebas@example.com",
                },
            )
            MiembroProtectora.objects.get_or_create(
                protectora=protectora, usuario=usuarios[cuenta],
                defaults={"rol": MiembroProtectora.Rol.RESPONSABLE},
            )
            protectoras.append(protectora)

        animal, _ = Animal.objects.get_or_create(
            protectora=protectoras[0], nombre="Luna de prueba",
            defaults={
                "especie": Animal.Especie.PERRO,
                "tamano": Animal.Tamano.MEDIANO,
                "descripcion": "Animal ficticio para probar Idóneo.",
            },
        )
        solicitud, _ = SolicitudAdopcion.objects.get_or_create(
            animal=animal, solicitante=usuarios["idoneo_adoptante"],
            defaults={"mensaje": "Solicitud ficticia para la práctica de Idóneo."},
        )
        self.stdout.write(self.style.SUCCESS(
            f"Solicitud #{solicitud.pk} preparada. Entrada: /idoneo/"
        ))

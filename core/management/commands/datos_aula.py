from apps.comunidad.models import CategoriaArticulo
from datetime import date
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.management.base import BaseCommand
from django.db import transaction
from apps.forum.models import CategoriaForo
from apps.petadvisor.models import CategoriaServicio, Servicio
from apps.protectora.models import Animal, MiembroProtectora, Protectora

class Command(BaseCommand):
    help = "Prepara cuentas ficticias y datos compartidos para la práctica local."

    @transaction.atomic
    def handle(self, *args, **options):
        cuentas = {}
        for nombre in [
            "ana",
            "luis",
            "marta",
            "centro",
            "otrocentro",
            "paseo",
            "autor",
            "editor",
            "moderador",
        ]:
            u, nuevo = get_user_model().objects.get_or_create(
                username=nombre,
                defaults={
                    "email": f"{nombre}@example.test",
                    "fecha_nacimiento": date(2000, 1, 1),
                },
            )
            if nuevo:
                u.set_password("Aula-PET-16")
                u.save()
            cuentas[nombre] = u
        for nombre, localidad, miembro in [
            ("Huellas", "Alcalá", "centro"),
            ("Patitas", "Getafe", "otrocentro"),
        ]:
            p, _ = Protectora.objects.get_or_create(
                nombre=nombre,
                defaults={
                    "localidad": localidad,
                    "provincia": "Madrid",
                    "contacto_publico": "Aula PET",
                },
            )
            MiembroProtectora.objects.get_or_create(
                protectora=p, usuario=cuentas[miembro], defaults={"rol": "responsable"}
            )
            Animal.objects.get_or_create(
                protectora=p,
                nombre="Luna" if miembro == "centro" else "Sol",
                defaults={
                    "especie": "perro",
                    "tamano": "pequeno",
                    "descripcion": "Animal ficticio para clase.",
                },
            )
        cat, _ = CategoriaServicio.objects.get_or_create(
            slug="paseo", defaults={"nombre": "Paseo"}
        )
        Servicio.objects.get_or_create(
            nombre="Paseos de aula",
            responsable=cuentas["paseo"],
            defaults={
                "categoria": cat,
                "municipio": "Alcalá",
                "provincia": "Madrid",
                "descripcion": "Paseos de prueba.",
                "contacto_publico": "Aula PET",
                "estado_publicacion": "publicado",
            },
        )
        CategoriaArticulo.objects.get_or_create(
            slug="convivencia", defaults={"nombre": "Convivencia"}
        )
        CategoriaForo.objects.get_or_create(
            slug="preguntas", defaults={"nombre": "Preguntas"}
        )
        for nombre, app, permiso in [
            ("autor", "comunidad", "add_articulo"),
            ("editor", "comunidad", "publicar_articulo"),
            ("moderador", "forum", "change_reportemensaje"),
        ]:
            cuentas[nombre].user_permissions.add(
                Permission.objects.get(content_type__app_label=app, codename=permiso)
            )
        self.stdout.write(
            "Datos preparados. Cuentas nuevas: contraseña local Aula-PET-16."
        )
from django.core.exceptions import ImproperlyConfigured
from django.core.management.base import BaseCommand, CommandError

from apps.idoneo.catalogo import DIRECTORIO_FORMULARIOS, catalogo_especies


class Command(BaseCommand):
    help = "Valida las especies y todos sus formularios JSON sin modificar datos."
    # La validación debe poder explicar incluso un catálogo que impide cargar choices.
    requires_system_checks = []

    def handle(self, *args, **options):
        try:
            especies = catalogo_especies()
            codigos = {especie["id"] for especie in especies}
            for carpeta in DIRECTORIO_FORMULARIOS.iterdir():
                if carpeta.is_dir() and any(carpeta.glob("*.json")) and carpeta.name not in codigos:
                    raise ImproperlyConfigured(f"La carpeta {carpeta.name} contiene formularios pero su especie no está registrada.")
        except (OSError, ImproperlyConfigured) as error:
            raise CommandError(str(error)) from error
        total = 0
        for especie in especies:
            cantidad = len(especie["formularios"])
            total += cantidad
            self.stdout.write(f'{especie["nombre"]} ({especie["id"]}): {cantidad} formularios')
        self.stdout.write(self.style.SUCCESS(f"Catálogo válido: {len(especies)} especies y {total} formularios."))

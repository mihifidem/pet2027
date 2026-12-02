from pathlib import Path
import shutil

# Ajusta esta ruta si el script no está en la raíz del proyecto (junto a manage.py)
BASE_DIR = Path(__file__).resolve().parent
APPS_DIR = BASE_DIR / "apps"


def limpiar_migraciones(apps_dir: Path, dry_run: bool = False) -> None:
  if not apps_dir.exists() or not apps_dir.is_dir():
    print(f"No se encontró el directorio de apps en: {apps_dir}")
    return

  eliminados = 0

  for app_path in sorted(apps_dir.iterdir()):
    if not app_path.is_dir():
      continue

    migrations_dir = app_path / "migrations"
    if not migrations_dir.exists() or not migrations_dir.is_dir():
      continue

    for item in sorted(migrations_dir.iterdir()):
      # Conservamos __init__.py para que siga siendo un paquete Python válido
      if item.name == "__init__.py":
        continue

      if dry_run:
        print(f"[DRY-RUN] Se eliminaría: {item}")
      else:
        if item.is_dir():
          shutil.rmtree(item)
        else:
          item.unlink()
        print(f"Eliminado: {item}")
      eliminados += 1

  modo = "simulados" if dry_run else "eliminados"
  print(f"\nProceso terminado. Elementos {modo}: {eliminados}")


if __name__ == "__main__":
  # Cambia dry_run=False cuando quieras borrar de verdad
  limpiar_migraciones(APPS_DIR, dry_run=True)
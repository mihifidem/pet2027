from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.db.models.signals import post_delete, post_migrate, post_save, pre_save
from django.dispatch import receiver

from .models import MiembroProtectora


GRUPO_MIEMBROS = "Miembros de protectora"


def grupo_miembros(using):
    grupo, _ = Group.objects.using(using).get_or_create(name=GRUPO_MIEMBROS)
    grupo.permissions.set(
        Permission.objects.using(using).filter(
            content_type__app_label="protectora",
            content_type__model="miembroprotectora",
            codename="gestionar_protectora",
        )
    )
    return grupo


def sincronizar_usuario(usuario_id, using):
    usuario = get_user_model().objects.using(using).filter(pk=usuario_id).first()
    if usuario is None:
        return
    if MiembroProtectora.objects.using(using).filter(usuario_id=usuario_id).exists():
        usuario.groups.add(grupo_miembros(using))
    else:
        usuario.groups.remove(
            *Group.objects.using(using).filter(name=GRUPO_MIEMBROS)
        )


@receiver(pre_save, sender=MiembroProtectora)
def recordar_usuario(sender, instance, raw, using, **kwargs):
    if not raw:
        instance._usuario_anterior_id = (
            MiembroProtectora.objects.using(using)
            .filter(pk=instance.pk)
            .values_list("usuario_id", flat=True)
            .first()
        )


@receiver(post_save, sender=MiembroProtectora)
def asignar_permisos(sender, instance, raw, using, **kwargs):
    if raw:
        return
    sincronizar_usuario(instance.usuario_id, using)
    if (
        instance._usuario_anterior_id is not None
        and instance._usuario_anterior_id != instance.usuario_id
    ):
        sincronizar_usuario(instance._usuario_anterior_id, using)


@receiver(post_delete, sender=MiembroProtectora)
def retirar_permisos(sender, instance, using, **kwargs):
    sincronizar_usuario(instance.usuario_id, using)


@receiver(post_migrate)
def integrar_miembros_existentes(sender, using, **kwargs):
    if sender.name == "apps.protectora":
        grupo_miembros(using).user_set.set(
            get_user_model().objects.using(using)
            .filter(pertenencias_protectora__isnull=False)
            .distinct()
        )

import os
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.urls import reverse


class CuentasTests(TestCase):
    def setUp(self):
        self.datos = {"username": "alumna", "email": "alumna@example.test",
                      "telefono": "000000000", "fecha_nacimiento": "2000-01-01", "ciudad": "Madrid",
                      "password1": "UnaClaveDeAula!2026", "password2": "UnaClaveDeAula!2026"}

    def test_registro_login_y_logout(self):
        registro = self.client.post(reverse("accounts:register"), self.datos)
        self.assertRedirects(registro, reverse("accounts:login"))
        usuario = get_user_model().objects.get(username="alumna")
        self.assertTrue(usuario.check_password(self.datos["password1"]))
        login = self.client.post(reverse("accounts:login"), {
            "username": usuario.username, "password": self.datos["password1"], "next": "/accounts/perfil/"})
        self.assertEqual(login.url, "/accounts/perfil/")
        self.assertEqual(self.client.session["_auth_user_id"], str(usuario.pk))
        self.assertEqual(self.client.get(reverse("accounts:logout")).status_code, 405)
        self.assertRedirects(self.client.post(reverse("accounts:logout")), reverse("accounts:login"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_rechaza_contrasenas_distintas(self):
        self.datos["password2"] = "Diferente"
        respuesta = self.client.post(reverse("accounts:register"), self.datos)
        self.assertFormError(respuesta.context["form"], "password2",
                             respuesta.context["form"].error_messages["password_mismatch"])
        self.assertFalse(get_user_model().objects.filter(username="alumna").exists())


class CoreUserFormsTests(TestCase):
    def test_registro_core_crea_usuario_configurado(self):
        from core.forms import RegistroForm

        form = RegistroForm(data={
            "username": "aula",
            "email": "aula@example.test",
            "telefono": "000000000",
            "fecha_nacimiento": "2000-01-01",
            "ciudad": "Madrid",
            "password1": "UnaClaveDeAula!2026",
            "password2": "UnaClaveDeAula!2026",
        })
        self.assertTrue(form.is_valid(), form.errors)
        usuario = form.save()
        self.assertTrue(get_user_model().objects.filter(pk=usuario.pk).exists())
        self.assertTrue(usuario.check_password("UnaClaveDeAula!2026"))

    def test_perfil_core_edita_ciudad_sin_cambiar_privilegios(self):
        from core.forms import PerfilForm

        usuario = get_user_model().objects.create_user(
            username="aula", fecha_nacimiento="2000-01-01", ciudad="Madrid"
        )
        form = PerfilForm(
            data={"ciudad": "Getafe", "is_staff": "on"}, instance=usuario
        )
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        usuario.refresh_from_db()
        self.assertEqual(usuario.ciudad, "Getafe")
        self.assertFalse(usuario.is_staff)


class CreatesuperuserTests(TestCase):
    def test_crea_superusuario_con_campos_obligatorios(self):
        with patch.dict(
            os.environ, {"DJANGO_SUPERUSER_PASSWORD": "UnaClaveDeAula!2026"}, clear=True
        ):
            call_command(
                "createsuperuser",
                interactive=False,
                username="admin_aula",
                email="admin@example.test",
                telefono="000000000",
                fecha_nacimiento="2000-01-01",
                ciudad="Madrid",
                verbosity=0,
            )

        usuario = get_user_model().objects.get(username="admin_aula")
        self.assertTrue(usuario.is_superuser)
        self.assertTrue(usuario.is_staff)
        self.assertTrue(usuario.check_password("UnaClaveDeAula!2026"))
        self.assertEqual(usuario.fecha_nacimiento.isoformat(), "2000-01-01")
        self.assertEqual(usuario.telefono, "000000000")
        self.assertEqual(usuario.ciudad, "Madrid")

    def test_fecha_ausente_produce_error_antes_de_guardar(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesMessage(CommandError, "fecha_nacimiento"):
                call_command(
                    "createsuperuser",
                    interactive=False,
                    username="admin_aula",
                    email="admin@example.test",
                    telefono="000000000",
                    ciudad="Madrid",
                    verbosity=0,
                )

        self.assertFalse(get_user_model().objects.filter(username="admin_aula").exists())

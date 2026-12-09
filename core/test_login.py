from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class LoginRedirectTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="usuario",
            password="ClaveDePrueba!2026",
            fecha_nacimiento="2000-01-01",
        )

    def test_perfil_incompleto_redirige_a_perfil(self):
        for nombre, apellidos in (
            ("", ""),
            ("Ana", ""),
            ("", "Pérez"),
            (" ", "Pérez"),
            ("Ana", " "),
        ):
            with self.subTest(nombre=nombre, apellidos=apellidos):
                self.user.first_name = nombre
                self.user.last_name = apellidos
                self.user.save(update_fields=["first_name", "last_name"])
                response = self.client.post(
                    reverse("login"),
                    {"username": "usuario", "password": "ClaveDePrueba!2026", "next": "/"},
                )
                self.assertRedirects(response, reverse("perfil"))
                self.client.logout()

    def test_perfil_completo_redirige_a_portada(self):
        self.user.first_name = "Ana"
        self.user.last_name = "Pérez"
        self.user.save(update_fields=["first_name", "last_name"])
        response = self.client.post(
            reverse("login"),
            {
                "username": "usuario",
                "password": "ClaveDePrueba!2026",
                "next": reverse("perfil"),
            },
        )
        self.assertRedirects(response, reverse("portada"))

    def test_login_incorrecto_no_redirige(self):
        response = self.client.post(
            reverse("login"), {"username": "usuario", "password": "incorrecta"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)


class PerfilRedirectTests(TestCase):
    def test_guardar_perfil_redirige_a_portada(self):
        user = get_user_model().objects.create_user(
            username="usuario",
            fecha_nacimiento="2000-01-01",
        )
        self.client.force_login(user)
        response = self.client.post(
            reverse("perfil"),
            {
                "first_name": "Ana",
                "last_name": "Pérez",
                "email": "ana@example.test",
                "ciudad": "Madrid",
            },
        )
        self.assertRedirects(response, reverse("portada"))
        user.refresh_from_db()
        self.assertEqual(user.first_name, "Ana")
        self.assertEqual(user.last_name, "Pérez")

    def test_perfil_invalido_no_redirige(self):
        user = get_user_model().objects.create_user(
            username="usuario",
            fecha_nacimiento="2000-01-01",
        )
        self.client.force_login(user)
        response = self.client.post(
            reverse("perfil"), {"email": "correo-invalido"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["form"], "email", "Introduzca una dirección de correo electrónico válida."
        )

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.protectora.models import Animal, MiembroProtectora, Protectora

from .models import SolicitudAdopcion


class SolicitudesMiembroProtectoraTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.miembro_usuario = get_user_model().objects.create_user(
            username="miembro_aula", fecha_nacimiento="2000-01-01"
        )
        solicitante = get_user_model().objects.create_user(
            username="solicitante_aula", fecha_nacimiento="2000-01-01"
        )
        cls.centro = Protectora.objects.create(
            nombre="Huellas", localidad="Madrid", provincia="Madrid",
            contacto_publico="Contacto de aula",
        )
        cls.otro_centro = Protectora.objects.create(
            nombre="Patitas", localidad="Getafe", provincia="Madrid",
            contacto_publico="Contacto de aula",
        )
        cls.miembro = MiembroProtectora.objects.create(
            protectora=cls.centro, usuario=cls.miembro_usuario
        )
        for centro, nombre, mensaje in (
            (cls.centro, "Luna", "Solicitud propia de aula"),
            (cls.otro_centro, "Sol", "Solicitud ajena de aula"),
        ):
            animal = Animal.objects.create(
                protectora=centro, nombre=nombre, especie="perro",
                tamano="pequeno", descripcion="Animal de aula",
            )
            solicitud = SolicitudAdopcion.objects.create(
                animal=animal, solicitante=solicitante, mensaje=mensaje
            )
            if centro == cls.centro:
                cls.solicitud = solicitud
            else:
                cls.otra_solicitud = solicitud

    def setUp(self):
        self.client.force_login(self.miembro_usuario)

    def test_miembro_nuevo_accede_desde_panel_y_gestiona_solicitudes(self):
        self.assertFalse(self.miembro_usuario.is_staff)
        self.assertFalse(self.miembro_usuario.is_superuser)
        ruta = reverse("adopciones:solicitudes_protectora", args=[self.centro.pk])
        self.assertContains(
            self.client.get(reverse("protectora:inicio")), f'href="{ruta}"'
        )
        for pagina in (ruta, reverse("adopciones:inicio")):
            respuesta = self.client.get(pagina)
            self.assertContains(respuesta, self.solicitud.mensaje)
            self.assertNotContains(respuesta, self.otra_solicitud.mensaje)
        respuesta = self.client.post(
            reverse("adopciones:cambiar", args=[self.solicitud.pk, "en_revision"])
        )
        self.assertEqual(respuesta.status_code, 302)
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, "en_revision")

    def test_no_accede_a_otra_protectora_ni_tras_perder_pertenencia(self):
        self.assertEqual(
            self.client.get(reverse(
                "adopciones:solicitudes_protectora", args=[self.otro_centro.pk]
            )).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(reverse(
                "adopciones:cambiar", args=[self.otra_solicitud.pk, "en_revision"]
            )).status_code,
            404,
        )
        self.miembro.delete()
        self.assertEqual(
            self.client.get(reverse(
                "adopciones:solicitudes_protectora", args=[self.centro.pk]
            )).status_code,
            404,
        )
        self.assertNotContains(
            self.client.get(reverse("adopciones:inicio")), self.solicitud.mensaje
        )

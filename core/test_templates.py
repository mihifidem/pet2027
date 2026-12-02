from django.test import SimpleTestCase
from django.urls import reverse


class PlantillasCompartidasTests(SimpleTestCase):
    def test_portada_muestra_enlaces_disponibles(self):
        respuesta = self.client.get(reverse("portada"))
        self.assertContains(respuesta, "Proyecto PET")
        self.assertContains(respuesta, f'href="{reverse("forum:inicio")}"')
        self.assertContains(respuesta, f'href="{reverse("protectora:inicio")}"')
        self.assertNotContains(respuesta, "Familias de acogida")
        self.assertNotContains(respuesta, "Opiniones sobre PET")

    def test_registro_y_login_cargan_plantillas_compartidas(self):
        for ruta in ("registro", "login"):
            with self.subTest(ruta=ruta):
                respuesta = self.client.get(reverse(ruta))
                self.assertEqual(respuesta.status_code, 200)
                self.assertContains(respuesta, "Inicio PET")
                self.assertContains(respuesta, "<form")

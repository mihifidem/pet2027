from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import resolve, reverse

from apps.forum.models import CategoriaForo, Hilo


class PlantillasCompartidasTests(SimpleTestCase):
    def test_buscador_en_raiz_conserva_rutas_con_prefijo(self):
        for nombre, sufijo in (("inicio", ""), ("mapa", "mapa/")):
            with self.subTest(nombre=nombre):
                ruta = reverse(f"buscador:{nombre}")
                ruta_raiz = reverse(f"buscador_raiz:{nombre}")
                self.assertEqual(ruta, f"/buscador/{sufijo}")
                self.assertEqual(ruta_raiz, f"/{sufijo}")
                self.assertEqual(resolve(ruta_raiz).func, resolve(ruta).func)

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


class EstiloCompartidoTests(TestCase):
    def test_secciones_comparten_estilo_y_conservan_su_contenido(self):
        usuario = get_user_model().objects.create_superuser(
            username="admin",
            password="ClaveDePrueba!2026",
            email="admin@example.test",
            telefono="000000000",
            fecha_nacimiento="2000-01-01",
            ciudad="Madrid",
        )
        categoria = CategoriaForo.objects.create(nombre="Consejos", slug="consejos")
        Hilo.objects.create(categoria=categoria, autor=usuario, titulo="Primer hilo")
        self.client.force_login(usuario)
        for ruta, contenido in (
            ("portada", "Proyecto PET"),
            ("buscador:inicio", "Animales disponibles"),
            ("dogwalkers:inicio", "Dogwalkers"),
            ("comunidad:inicio", "Guau Guau Miau Miau"),
            ("forum:inicio", "Primer hilo"),
            ("auditoria:inicio", "Actividad del admin"),
        ):
            with self.subTest(ruta=ruta):
                respuesta = self.client.get(reverse(ruta))
                self.assertContains(respuesta, contenido)
                self.assertContains(respuesta, "class=\"site-header\"")
                self.assertContains(respuesta, "--teal: #075e69")

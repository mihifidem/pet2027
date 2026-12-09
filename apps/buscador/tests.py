from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse

from apps.protectora.models import Animal, FotoAnimal, Protectora
from .geocodificacion import ErrorGeocodificacion, localizar
from .models import UbicacionLocalidad


class CatalogoFotosTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.protectora = Protectora.objects.create(
            nombre="Refugio", localidad="Madrid", provincia="Madrid",
            contacto_publico="Contacto de prueba",
        )

    def crear_animal(self, nombre):
        return Animal.objects.create(
            protectora=self.protectora, nombre=nombre, especie="perro",
            tamano="mediano", descripcion="Animal de prueba",
            estado_publicacion="publicado",
        )

    def test_muestra_primera_foto_y_animal_sin_fotos(self):
        animal = self.crear_animal("Luna")
        self.crear_animal("Sol")
        FotoAnimal.objects.create(
            animal=animal, imagen="despues.jpg", texto_alternativo="Segunda foto", orden=2,
        )
        primera = FotoAnimal.objects.create(
            animal=animal, imagen="primera.jpg", texto_alternativo="Luna jugando", orden=1,
        )
        FotoAnimal.objects.create(
            animal=animal, imagen="empate.jpg", texto_alternativo="Otra foto", orden=1,
        )

        respuesta = self.client.get(reverse("buscador:inicio"))

        self.assertContains(respuesta, f'src="{primera.imagen.url}"')
        self.assertContains(respuesta, 'alt="Luna jugando"')
        self.assertNotContains(respuesta, "despues.jpg")
        self.assertNotContains(respuesta, "empate.jpg")
        self.assertContains(respuesta, "Sin foto")
        self.assertContains(respuesta, reverse("protectora:detalle", args=[animal.pk]))

    def test_muestra_fotos_de_la_pagina_solicitada(self):
        for i in range(11):
            animal = self.crear_animal(f"Animal {i}")
            FotoAnimal.objects.create(
                animal=animal, imagen=f"foto-{i}.jpg",
                texto_alternativo=f"Foto {i}",
            )

        respuesta = self.client.get(reverse("buscador:inicio"), {"page": 2})

        self.assertContains(respuesta, "foto-10.jpg")
        self.assertNotContains(respuesta, "foto-0.jpg")

    def test_iconos_describen_especie_y_sexo(self):
        perro = self.crear_animal("Luna")
        perro.sexo = "hembra"
        perro.save(update_fields=["sexo"])
        gato = self.crear_animal("Sol")
        gato.especie = "gato"
        gato.sexo = "macho"
        gato.save(update_fields=["especie", "sexo"])
        self.crear_animal("Desconocido")

        respuesta = self.client.get(reverse("buscador:inicio"))

        self.assertContains(respuesta, 'class="species-icon species-female" role="img" aria-label="Perro, Hembra"')
        self.assertContains(respuesta, 'class="species-icon species-male" role="img" aria-label="Gato, Macho"')
        self.assertContains(respuesta, 'aria-label="Perro, Desconocido"')
        self.assertContains(respuesta, "bi-gender-male")
        self.assertContains(respuesta, "bi-gender-female")
        self.assertContains(respuesta, "bi-question-circle")


class MapaAnimalesTests(CatalogoFotosTests):
    def test_mapa_respeta_filtros_y_muestra_todos_los_resultados(self):
        for i in range(11):
            self.crear_animal(f"Perro {i}")
        gato = self.crear_animal("Gato oculto")
        gato.especie = "gato"
        gato.save(update_fields=["especie"])

        respuesta = self.client.get(reverse("buscador:mapa"), {"especie": "perro", "page": 2})

        self.assertContains(respuesta, "Perro 0")
        self.assertContains(respuesta, "Perro 10")
        self.assertNotContains(respuesta, "Gato oculto")
        self.assertContains(respuesta, "Madrid")
        self.assertContains(respuesta, 'especie=perro')
        self.assertEqual(respuesta.headers["Referrer-Policy"], "strict-origin-when-cross-origin")

    @patch("apps.buscador.geocodificacion._consultar_servicio", return_value=(40.4, -3.7))
    def test_ubicacion_usa_cache_por_localidad(self, consultar):
        self.crear_animal("Luna")
        ruta = reverse("buscador:ubicacion", args=[self.protectora.pk])

        primera = self.client.get(ruta)
        segunda = self.client.get(ruta)

        self.assertEqual(primera.json(), {"encontrada": True, "latitud": 40.4, "longitud": -3.7})
        self.assertEqual(segunda.json(), primera.json())
        consultar.assert_called_once_with("madrid", "madrid")

    @patch("apps.buscador.geocodificacion._consultar_servicio", return_value=None)
    def test_ubicacion_no_encontrada_se_cachea(self, consultar):
        self.assertIsNone(localizar("Madrid", "Madrid"))
        self.assertIsNone(localizar(" madrid ", "MADRID"))
        consultar.assert_called_once()

    @patch("apps.buscador.geocodificacion._consultar_servicio", side_effect=ErrorGeocodificacion("Error"))
    def test_error_de_servicio_no_se_cachea(self, consultar):
        self.crear_animal("Luna")
        respuesta = self.client.get(reverse("buscador:ubicacion", args=[self.protectora.pk]))
        self.assertEqual(respuesta.status_code, 503)
        self.assertIn("error", respuesta.json())
        self.assertFalse(UbicacionLocalidad.objects.exists())

    def test_ubicacion_no_expone_protectoras_sin_animales_disponibles(self):
        respuesta = self.client.get(reverse("buscador:ubicacion", args=[self.protectora.pk]))
        self.assertEqual(respuesta.status_code, 404)

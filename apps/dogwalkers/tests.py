from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from apps.petadvisor.models import CategoriaServicio, Servicio

from .models import AnuncioPaseo, PerfilPaseador, SolicitudPresupuesto


class PresupuestosDogwalkersTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.paseador = get_user_model().objects.create_user(
            username="paseador_aula", fecha_nacimiento="2000-01-01"
        )
        cls.cliente = get_user_model().objects.create_user(
            username="cliente_aula", fecha_nacimiento="2000-01-01"
        )
        cls.otro = get_user_model().objects.create_user(
            username="otro_aula", fecha_nacimiento="2000-01-01"
        )
        cls.categoria = CategoriaServicio.objects.create(
            nombre="Dog walker", slug="dog-walker"
        )
        cls.servicio = Servicio.objects.create(
            responsable=cls.paseador, categoria=cls.categoria,
            nombre="Paseos de aula", descripcion="Paseos individuales",
            municipio="Madrid", provincia="Madrid", contacto_publico="Contacto de aula",
            estado_publicacion="publicado",
        )
        cls.otro_servicio = Servicio.objects.create(
            responsable=cls.otro, categoria=cls.categoria,
            nombre="Otros paseos", descripcion="Otro servicio",
            municipio="Madrid", provincia="Madrid", contacto_publico="Contacto de aula",
            estado_publicacion="publicado",
        )
        cls.perfil = PerfilPaseador.objects.create(
            usuario=cls.paseador, presentacion="Paseos tranquilos",
            experiencia="Experiencia de aula",
        )
        cls.anuncio = AnuncioPaseo.objects.create(
            perfil=cls.perfil, servicio=cls.servicio, zona_cobertura="Centro",
            disponibilidad="Mañanas", tarifa_orientativa=Decimal("12.00"),
        )

    def setUp(self):
        self.peticion = {
            "zona": "Centro", "horario_pedido": "Lunes a las 9",
            "duracion_minutos": 30, "numero_animales": 1, "mensaje": "Solicitud de aula",
        }
        self.respuesta = {"importe": "15.50", "disponibilidad": "Lunes a las 9:30"}

    def pedir(self):
        self.client.force_login(self.cliente)
        respuesta = self.client.post(
            reverse("dogwalkers:pedir", args=[self.anuncio.pk]), self.peticion
        )
        self.assertRedirects(respuesta, reverse("dogwalkers:bandejas"))
        return SolicitudPresupuesto.objects.latest("pk")

    def responder(self, solicitud):
        self.client.force_login(self.paseador)
        respuesta = self.client.post(
            reverse("dogwalkers:responder", args=[solicitud.pk]), self.respuesta
        )
        self.assertRedirects(respuesta, reverse("dogwalkers:bandejas"))

    def test_perfil_anuncio_y_enlace_real_desde_petadvisor(self):
        self.anuncio.delete()
        self.perfil.delete()
        self.client.force_login(self.paseador)
        self.assertContains(
            self.client.get(reverse("dogwalkers:anuncio")),
            "Completa tu perfil", status_code=400,
        )
        respuesta = self.client.post(reverse("dogwalkers:perfil"), {
            "presentacion": "Mi presentación", "experiencia": "Mi experiencia",
            "usuario": self.otro.pk,
        })
        self.assertRedirects(respuesta, reverse("dogwalkers:bandejas"))
        perfil = PerfilPaseador.objects.get(usuario=self.paseador)
        respuesta = self.client.post(reverse("dogwalkers:anuncio"), {
            "servicio": self.servicio.pk, "zona_cobertura": "Centro",
            "disponibilidad": "Mañanas", "tarifa_orientativa": "12.00", "activo": "on",
            "perfil": self.otro.pk,
        })
        self.assertRedirects(respuesta, reverse("dogwalkers:bandejas"))
        anuncio = AnuncioPaseo.objects.get(servicio=self.servicio)
        self.assertEqual(anuncio.perfil, perfil)
        ruta = reverse("dogwalkers:detalle", args=[anuncio.pk])
        self.assertContains(
            self.client.get(reverse("petadvisor:detalle", args=[self.servicio.pk])),
            f'href="{ruta}"',
        )
        self.client.logout()
        ficha = self.client.get(ruta)
        for texto in ("Mi presentación", "Mi experiencia", "Centro", "Mañanas", "EUR"):
            self.assertContains(ficha, texto)
        self.assertContains(
            ficha, f'href="{reverse("dogwalkers:pedir", args=[anuncio.pk])}"'
        )

    def test_cliente_y_destinatario_se_asignan_en_servidor(self):
        self.peticion.update({
            "cliente": self.otro.pk, "paseador": self.cliente.pk,
            "anuncio": 99999, "estado": "aceptada", "importe": "1.00",
        })
        solicitud = self.pedir()
        self.assertEqual(solicitud.cliente, self.cliente)
        self.assertEqual(solicitud.paseador, self.paseador)
        self.assertEqual(solicitud.anuncio, self.anuncio)
        self.assertEqual(solicitud.estado, "pendiente")
        self.assertIsNone(solicitud.importe)

    def test_peticion_exige_login_y_no_admite_solicitarse_a_si_mismo(self):
        for ruta in (
            reverse("dogwalkers:pedir", args=[self.anuncio.pk]),
            reverse("dogwalkers:bandejas"),
        ):
            self.assertRedirects(
                self.client.get(ruta), reverse("login") + "?next=" + ruta,
                fetch_redirect_response=False,
            )
        self.client.force_login(self.paseador)
        self.assertContains(
            self.client.post(reverse("dogwalkers:pedir", args=[self.anuncio.pk]), self.peticion),
            "a ti mismo", status_code=400,
        )
        self.assertFalse(SolicitudPresupuesto.objects.exists())

    def test_anuncio_ajeno_y_servicios_no_validos_se_rechazan(self):
        self.client.force_login(self.otro)
        self.assertEqual(
            self.client.post(reverse("dogwalkers:anuncio", args=[self.anuncio.pk])).status_code,
            404,
        )
        self.client.force_login(self.paseador)
        categoria_otra = CategoriaServicio.objects.create(nombre="Otro", slug="otro")
        otro_tipo = Servicio.objects.create(
            responsable=self.paseador, categoria=categoria_otra,
            nombre="Otro tipo", descripcion="Otro", municipio="Madrid",
            provincia="Madrid", contacto_publico="Contacto",
        )
        for servicio in (self.otro_servicio, otro_tipo):
            with self.subTest(servicio=servicio.pk):
                respuesta = self.client.post(reverse("dogwalkers:anuncio"), {
                    "servicio": servicio.pk, "zona_cobertura": "Centro",
                    "disponibilidad": "Mañanas", "activo": "on",
                })
                self.assertIn("servicio", respuesta.context["form"].errors)
        with self.assertRaises(ValidationError):
            AnuncioPaseo(
                perfil=self.perfil, servicio=self.otro_servicio,
                zona_cobertura="Centro", disponibilidad="Mañanas",
            ).full_clean()
        self.assertEqual(AnuncioPaseo.objects.count(), 1)

    def test_no_se_piden_presupuestos_de_anuncios_no_publicos(self):
        self.client.force_login(self.cliente)
        for cambio in ("inactivo", "borrador", "categoria", "responsable"):
            with self.subTest(cambio=cambio):
                self.anuncio.activo = cambio != "inactivo"
                self.anuncio.save()
                self.servicio.estado_publicacion = (
                    "borrador" if cambio == "borrador" else "publicado"
                )
                self.servicio.categoria = (
                    CategoriaServicio.objects.create(nombre="Otra", slug="otra")
                    if cambio == "categoria" else self.categoria
                )
                self.servicio.responsable = (
                    self.otro if cambio == "responsable" else self.paseador
                )
                self.servicio.save()
                self.assertEqual(self.client.get(
                    reverse("dogwalkers:detalle", args=[self.anuncio.pk])
                ).status_code, 404)
                self.assertEqual(self.client.post(
                    reverse("dogwalkers:pedir", args=[self.anuncio.pk]), self.peticion
                ).status_code, 404)
        self.assertFalse(SolicitudPresupuesto.objects.exists())

    def test_peticion_rechaza_cantidades_cero(self):
        self.client.force_login(self.cliente)
        for campo in ("duracion_minutos", "numero_animales"):
            with self.subTest(campo=campo):
                datos = {**self.peticion, campo: 0}
                respuesta = self.client.post(
                    reverse("dogwalkers:pedir", args=[self.anuncio.pk]), datos
                )
                self.assertIn(campo, respuesta.context["form"].errors)
        self.assertFalse(SolicitudPresupuesto.objects.exists())

    def test_bandejas_no_muestran_solicitudes_de_otros_usuarios(self):
        solicitud = self.pedir()
        SolicitudPresupuesto.objects.create(
            anuncio=self.anuncio, cliente=self.otro, paseador=self.paseador,
            **{**self.peticion, "mensaje": "Solicitud privada de otro cliente"},
        )
        self.assertNotContains(
            self.client.get(reverse("dogwalkers:bandejas")),
            "Solicitud privada de otro cliente",
        )
        self.client.force_login(self.otro)
        self.assertNotContains(
            self.client.get(reverse("dogwalkers:bandejas")), solicitud.mensaje
        )
        self.client.force_login(self.paseador)
        self.assertContains(
            self.client.get(reverse("dogwalkers:bandejas")), solicitud.mensaje
        )

    def test_solo_destinatario_responde_con_precio_y_disponibilidad_validos(self):
        solicitud = self.pedir()
        ruta = reverse("dogwalkers:responder", args=[solicitud.pk])
        for usuario in (self.cliente, self.otro):
            self.client.force_login(usuario)
            self.assertEqual(self.client.get(ruta).status_code, 404)
            self.assertEqual(self.client.post(ruta, self.respuesta).status_code, 404)
        self.client.force_login(self.paseador)
        for datos in (
            {"importe": "-1", "disponibilidad": "Mañanas"},
            {"importe": "15", "disponibilidad": ""},
        ):
            respuesta = self.client.post(ruta, datos)
            self.assertTrue(respuesta.context["form"].errors)
            solicitud.refresh_from_db()
            self.assertEqual(solicitud.estado, "pendiente")
        self.responder(solicitud)
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado, "respondida")
        self.assertEqual(solicitud.importe, Decimal("15.50"))
        self.assertEqual(solicitud.disponibilidad_respuesta, "Lunes a las 9:30")
        self.assertIsNotNone(solicitud.respondida_en)
        self.assertEqual(self.client.post(ruta, {
            "importe": "99", "disponibilidad": "Otro horario"
        }).status_code, 400)
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.importe, Decimal("15.50"))

    def test_cliente_acepta_o_rechaza_una_sola_vez_tras_respuesta(self):
        for decision in ("aceptada", "rechazada"):
            with self.subTest(decision=decision):
                solicitud = self.pedir()
                ruta = reverse("dogwalkers:decidir", args=[solicitud.pk, decision])
                self.assertEqual(self.client.get(ruta).status_code, 405)
                self.assertEqual(self.client.post(ruta).status_code, 400)
                self.responder(solicitud)
                for usuario in (self.paseador, self.otro):
                    self.client.force_login(usuario)
                    self.assertEqual(self.client.post(ruta).status_code, 404)
                self.client.force_login(self.cliente)
                self.assertEqual(self.client.post(reverse(
                    "dogwalkers:decidir", args=[solicitud.pk, "pendiente"]
                )).status_code, 400)
                self.assertRedirects(
                    self.client.post(ruta), reverse("dogwalkers:bandejas")
                )
                solicitud.refresh_from_db()
                self.assertEqual(solicitud.estado, decision)
                self.assertIsNotNone(solicitud.decidida_en)
                fecha_decision = solicitud.decidida_en
                self.assertEqual(self.client.post(ruta).status_code, 400)
                solicitud.refresh_from_db()
                self.assertEqual(solicitud.decidida_en, fecha_decision)

    def test_cambio_de_responsable_no_transfiere_peticiones_existentes(self):
        solicitud = self.pedir()
        self.servicio.responsable = self.otro
        self.servicio.save(update_fields=["responsable"])
        self.client.force_login(self.otro)
        self.assertEqual(self.client.post(
            reverse("dogwalkers:responder", args=[solicitud.pk]), self.respuesta
        ).status_code, 404)
        self.responder(solicitud)
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.paseador, self.paseador)

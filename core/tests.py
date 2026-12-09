from datetime import timedelta

from acogidas.models import Acogida, FamiliaAcogida
from adopciones.models import Adopcion, SolicitudAdopcion
from apps.busacdor.models import AlertaAnimal
from comunidad.models import Articulo, CategoriaArticulo
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from forum.models import CategoriaForo, Hilo, ReporteMensaje
from idoneidad.models import InformeIdoneidad
from paseadores.models import AnuncioPaseo, SolicitudPresupuesto
from petadvisor.models import FavoritoServicio, Servicio
from protectora.models import Animal
from reviews.models import OpinionWeb
from voluntariado.models import TurnoVoluntariado

from django.contrib.auth import get_user_model

Usuario = get_user_model()


class RecorridosPET(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("datos_aula", verbosity=0)

    def setUp(self):
        self.animal = Animal.objects.get(nombre="Luna")
        self.centro = self.animal.protectora

    def entrar(self, nombre):
        self.client.force_login(Usuario.objects.get(username=nombre))

    def enviar(self, ruta, *args, datos=None):
        return self.client.post(reverse(ruta, args=args), data=datos or {})

    def test_portada_y_entradas(self):
        self.entrar("centro")
        self.assertEqual(self.client.get("/").status_code, 200)
        for app in (
            "protectora",
            "buscador",
            "adopciones",
            "acogidas",
            "voluntariado",
            "petadvisor",
            "paseadores",
            "idoneidad",
            "comunidad",
            "forum",
            "reviews",
        ):
            with self.subTest(app=app):
                self.assertEqual(
                    self.client.get(reverse(app + ":inicio")).status_code, 200
                )

    def test_publicacion_y_aviso(self):
        self.entrar("ana")
        self.enviar(
            "buscador:guardar",
            datos={
                "especie": "perro",
                "tamano": "pequeno",
                "provincia": "Madrid",
                "nombre": "Perros de Madrid",
            },
        )
        self.entrar("otrocentro")
        self.assertEqual(
            self.enviar("protectora:publicar", self.animal.pk).status_code, 404
        )
        self.assertEqual(
            self.client.get(
                reverse("protectora:detalle", args=[self.animal.pk])
            ).status_code,
            404,
        )
        self.entrar("centro")
        for _ in range(2):
            self.enviar("protectora:publicar", self.animal.pk)
        self.assertEqual(AlertaAnimal.objects.count(), 1)
        self.assertContains(self.client.get(reverse("buscador:inicio")), "Luna")

    def test_solicitud_informe_y_formalizacion(self):
        self.entrar("centro")
        self.enviar("protectora:publicar", self.animal.pk)
        self.entrar("ana")
        self.enviar(
            "adopciones:solicitar",
            self.animal.pk,
            datos={"mensaje": "Quiero conocer a Luna"},
        )
        s = SolicitudAdopcion.objects.get()
        self.enviar(
            "idoneidad:cuestionario",
            s.pk,
            datos=dict(
                vivienda="Piso",
                horarios="Mañanas",
                experiencia="Sí",
                convivencia="Sola",
            ),
        )
        self.entrar("centro")
        self.assertEqual(self.enviar("idoneidad:generar", s.pk).status_code, 400)
        self.enviar(
            "idoneidad:evaluar",
            s.pk,
            datos=dict(
                manejo="Tranquilo", convivencia="Observada", necesidades="Paseo diario"
            ),
        )
        self.enviar("idoneidad:generar", s.pk)
        self.assertEqual(
            InformeIdoneidad.objects.get().snapshot_cuestionario["horarios"], "Mañanas"
        )
        for destino in ("en_revision", "aprobada"):
            self.enviar("adopciones:cambiar", s.pk, destino)
        self.enviar("adopciones:formalizar", s.pk)
        self.assertEqual(self.enviar("adopciones:formalizar", s.pk).status_code, 400)
        self.assertEqual(Adopcion.objects.count(), 1)
        self.assertNotContains(self.client.get(reverse("buscador:inicio")), "Luna")

    def test_acogida(self):
        self.entrar("centro")
        f = FamiliaAcogida.objects.create(
            protectora=self.centro,
            usuario_contacto=Usuario.objects.get(username="ana"),
            localidad="Madrid",
            capacidad=2,
        )
        datos = {
            "animal": self.animal.pk,
            "fecha_inicio": timezone.localdate().isoformat(),
        }
        for _ in range(2):
            self.enviar("acogidas:asignar", f.pk, datos=datos)
        a = Acogida.objects.get()
        self.enviar("acogidas:cerrar", a.pk)
        a.refresh_from_db()
        self.assertIsNotNone(a.fecha_real_fin)
        self.animal.refresh_from_db()
        self.assertEqual(self.animal.estado_disponibilidad, "disponible")

    def test_turno(self):
        inicio = timezone.now() + timedelta(days=1)
        t = TurnoVoluntariado.objects.create(
            protectora=self.centro,
            titulo="Paseo",
            tipo_actividad="paseo",
            lugar="Parque",
            inicio=inicio,
            fin=inicio + timedelta(hours=1),
            plazas=2,
        )
        for nombre in ("ana", "luis"):
            self.entrar(nombre)
            self.enviar("voluntariado:inscribir", t.pk)
        self.entrar("marta")
        self.assertEqual(self.enviar("voluntariado:inscribir", t.pk).status_code, 400)
        self.entrar("ana")
        self.enviar("voluntariado:cancelar", t.pk)
        self.entrar("marta")
        self.assertEqual(self.enviar("voluntariado:inscribir", t.pk).status_code, 302)
        self.assertEqual(t.inscripciones.filter(estado="confirmada").count(), 2)

    def test_servicio_y_presupuesto(self):
        servicio = Servicio.objects.get()
        self.entrar("paseo")
        self.enviar(
            "paseadores:perfil",
            datos={"presentacion": "Hola", "experiencia": "Dos años"},
        )
        self.enviar(
            "paseadores:anuncio",
            datos={
                "servicio": servicio.pk,
                "zona_cobertura": "Centro",
                "disponibilidad": "Mañanas",
                "tarifa_orientativa": "12",
            },
        )
        anuncio = AnuncioPaseo.objects.get()
        self.entrar("ana")
        for _ in range(2):
            self.enviar("petadvisor:guardar", servicio.pk)
        self.assertEqual(FavoritoServicio.objects.count(), 1)
        self.enviar(
            "petadvisor:valorar",
            servicio.pk,
            datos={"puntuacion": 5, "comentario": "Puntual"},
        )
        self.assertEqual(servicio.valoraciones.count(), 1)
        self.enviar(
            "paseadores:pedir",
            anuncio.pk,
            datos={
                "zona": "Centro",
                "horario_pedido": "9h",
                "duracion_minutos": 30,
                "numero_animales": 1,
            },
        )
        s = SolicitudPresupuesto.objects.get()
        self.assertEqual(self.enviar("paseadores:responder", s.pk).status_code, 404)
        self.entrar("paseo")
        self.enviar(
            "paseadores:responder",
            s.pk,
            datos={"importe": "15", "horario_ofrecido": "9h"},
        )
        self.entrar("ana")
        self.enviar("paseadores:decidir", s.pk, "aceptada")
        s.refresh_from_db()
        self.assertEqual(s.estado, "aceptada")

    def test_blog(self):
        self.entrar("autor")
        self.enviar(
            "comunidad:editar",
            datos={
                "categoria": CategoriaArticulo.objects.get().pk,
                "titulo": "Primer paseo",
                "slug": "primer-paseo",
                "resumen": "Antes de salir",
                "contenido": "Prepara la correa.",
            },
        )
        a = Articulo.objects.get()
        url = reverse("comunidad:detalle", args=[a.slug])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.enviar("comunidad:publicar", a.pk).status_code, 403)
        self.entrar("editor")
        self.enviar("comunidad:publicar", a.pk)
        self.assertContains(self.client.get(url), "Prepara la correa.")

    def test_foro(self):
        self.entrar("ana")
        self.enviar(
            "forum:abrir",
            CategoriaForo.objects.get().pk,
            datos={"titulo": "Paseos", "contenido": "¿Dónde quedamos?"},
        )
        h = Hilo.objects.get()
        self.entrar("luis")
        self.enviar("forum:responder", h.pk, datos={"contenido": "Parque"})
        self.enviar("forum:reportar", h.mensajes.last().pk, datos={"motivo": "Revisar"})
        self.entrar("moderador")
        self.enviar(
            "forum:resolver",
            ReporteMensaje.objects.get().pk,
            datos={"accion": "cerrar"},
        )
        self.entrar("ana")
        self.assertEqual(
            self.enviar(
                "forum:responder", h.pk, datos={"contenido": "Otra"}
            ).status_code,
            404,
        )
        self.assertEqual(h.mensajes.count(), 2)

    def test_opiniones(self):
        self.entrar("ana")
        datos = {
            "seccion": "Buscador",
            "puntuacion": 6,
            "comentario": "Encontré el filtro",
        }
        self.enviar("reviews:crear", datos=datos)
        self.assertFalse(OpinionWeb.objects.exists())
        datos["puntuacion"] = 4
        self.enviar("reviews:crear", datos=datos)
        self.assertContains(
            self.client.get(reverse("reviews:inicio")), datos["comentario"]
        )
        self.entrar("luis")
        self.assertNotContains(
            self.client.get(reverse("reviews:inicio")), datos["comentario"]
        )


class PerfilTests(TestCase):
    def test_usuario_edita_solo_su_perfil(self):
        ana = Usuario.objects.create_user(
            username="ana", email="ana@example.test", fecha_nacimiento="2000-01-01"
        )
        luis = Usuario.objects.create_user(
            username="luis", email="luis@example.test", fecha_nacimiento="2000-01-01"
        )
        url = reverse("perfil")
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(ana)
        respuesta = self.client.post(url, {
            "email": ana.email, "ciudad": "Alcalá", "id": luis.pk, "is_staff": "on",
        })
        self.assertRedirects(respuesta, reverse("portada"))
        ana.refresh_from_db()
        luis.refresh_from_db()
        self.assertEqual(ana.ciudad, "Alcalá")
        self.assertFalse(ana.is_staff)
        self.assertEqual(luis.ciudad, "")

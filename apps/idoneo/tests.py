from io import StringIO
from copy import deepcopy
import json
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse

from apps.adopciones.models import Adopcion, SolicitudAdopcion
from apps.protectora.models import Animal, MiembroProtectora, Protectora
from apps.protectora.especies import opciones_especie

from .models import CuestionarioAdoptante, EvaluacionComportamiento, InformeIdoneidad
from .catalogo import catalogo_especies, formularios_por_especie, validar_formulario
from .forms import CuestionarioForm
from .services import asignar_formulario, generar_informe


class DatosRecorridoIdoneo(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.adoptante = User.objects.create_user(
            username="familia", password="Prueba-PET-16", fecha_nacimiento="1998-01-01"
        )
        cls.gestor = User.objects.create_user(username="centro", fecha_nacimiento="1998-01-01")
        cls.otro = User.objects.create_user(username="otrocentro", fecha_nacimiento="1998-01-01")
        cls.otra_familia = User.objects.create_user(username="otrafamilia", fecha_nacimiento="1998-01-01")
        cls.protectora = Protectora.objects.create(nombre="Huellas", localidad="Madrid", provincia="Madrid")
        cls.otra_protectora = Protectora.objects.create(nombre="Patitas", localidad="Madrid", provincia="Madrid")
        MiembroProtectora.objects.create(protectora=cls.protectora, usuario=cls.gestor)
        MiembroProtectora.objects.create(protectora=cls.otra_protectora, usuario=cls.otro)
        cls.animal = Animal.objects.create(
            protectora=cls.protectora, nombre="Luna", especie="perro", tamano="mediano"
        )
        cls.otro_animal = Animal.objects.create(
            protectora=cls.otra_protectora, nombre="Toby", especie="perro", tamano="mediano"
        )
        cls.solicitud = SolicitudAdopcion.objects.create(
            animal=cls.animal, solicitante=cls.adoptante, mensaje="Quiero conocer a Luna"
        )
        cls.otra_solicitud = SolicitudAdopcion.objects.create(
            animal=cls.otro_animal, solicitante=cls.otra_familia, mensaje="Quiero conocer a Toby"
        )
        cls.respuestas = {
            "vivienda": "Piso con terraza", "horarios": "Trabajo de 8 a 15",
            "experiencia": "He tenido un perro", "convivencia": "Dos adultos",
        }
        cls.observaciones = {
            "manejo": "Tranquila con la correa", "convivencia": "Se acerca sin miedo",
            "necesidades": "Tres paseos al día",
            "compatibilidad_ninos": "con_precaucion", "compatibilidad_animales": "apto",
        }

    def url(self, nombre):
        return reverse(f"idoneidad:{nombre}", args=[self.solicitud.pk])

    def crear_entradas(self):
        cuestionario = CuestionarioAdoptante.objects.create(
            solicitud=self.solicitud, respuestas=self.respuestas
        )
        evaluacion = EvaluacionComportamiento.objects.create(
            animal=self.animal, evaluador=self.gestor,
            observaciones={campo: self.observaciones[campo] for campo in ["manejo", "convivencia", "necesidades"]},
        )
        return cuestionario, evaluacion

    def asignar_cuestionario(self, solicitud=None, nivel=1):
        solicitud = solicitud or self.solicitud
        return asignar_formulario(
            solicitud, formularios_por_especie(solicitud.animal.especie)[nivel - 1], self.gestor,
        )

    def enviar_respuestas(self, datos, solicitud=None):
        solicitud = solicitud or self.solicitud
        cuestionario = CuestionarioAdoptante.objects.get(solicitud=solicitud)
        return self.client.post(reverse("idoneidad:cuestionario", args=[solicitud.pk]), {
            **datos, "version_asignacion": cuestionario.version_asignacion,
        })


class RecorridoIdoneoTests(DatosRecorridoIdoneo):

    def test_recorrido_completo_y_copia_historica(self):
        self.client.force_login(self.gestor)
        self.assertEqual(self.client.post(self.url("generar")).status_code, 400)
        self.assertFalse(InformeIdoneidad.objects.exists())

        self.asignar_cuestionario()
        self.client.force_login(self.adoptante)
        self.assertRedirects(self.enviar_respuestas(self.respuestas), reverse("idoneidad:home"))
        self.client.force_login(self.gestor)
        self.assertEqual(self.client.post(self.url("generar")).status_code, 400)
        self.assertFalse(InformeIdoneidad.objects.exists())
        self.assertRedirects(self.client.post(self.url("evaluar"), self.observaciones), reverse("idoneidad:home"))
        respuesta = self.client.post(self.url("generar"), follow=True)
        self.assertContains(respuesta, "Trabajo de 8 a 15")
        self.assertContains(respuesta, "Tres paseos al día")
        informe = InformeIdoneidad.objects.get()
        self.assertEqual(informe.estado, "generado")
        self.assertEqual(informe.evaluacion.evaluador, self.gestor)

        self.client.force_login(self.adoptante)
        nuevos_datos = {**self.respuestas, "horarios": "Ahora teletrabajo"}
        self.enviar_respuestas(nuevos_datos)
        self.assertEqual(CuestionarioAdoptante.objects.count(), 1)
        self.assertContains(self.client.get(self.url("cuestionario")), "Ahora teletrabajo")
        self.assertNotContains(self.client.get(reverse("idoneidad:home")), "Ejercicio de aula")
        evaluacion = informe.evaluacion
        evaluacion.observaciones = {"necesidades": "Necesidades actualizadas"}
        evaluacion.save()
        informe.refresh_from_db()
        self.assertEqual(informe.snapshot_cuestionario["horarios"], "Trabajo de 8 a 15")
        self.assertEqual(informe.snapshot_evaluacion["necesidades"], "Tres paseos al día")
        self.assertEqual(informe.resultado_estructurado["necesidades_observadas"], "Tres paseos al día")

        self.client.force_login(self.gestor)
        url_revision = reverse("idoneidad:revisar", args=[informe.pk])
        self.assertContains(self.client.get(url_revision), "Trabajo de 8 a 15")
        informe.refresh_from_db()
        self.assertIsNone(informe.revisor)
        self.assertEqual(self.client.post(url_revision, {"observaciones": "Falta confirmar"}).status_code, 200)
        informe.refresh_from_db()
        self.assertEqual(informe.estado, "generado")
        self.assertRedirects(self.client.post(url_revision, {
            "observaciones": "Consultar quién realizará los paseos.", "confirmar": "on",
        }), reverse("idoneidad:home"))
        informe.refresh_from_db()
        self.assertEqual(informe.estado, "revisado")
        self.assertEqual(informe.revisor, self.gestor)
        self.assertIsNotNone(informe.fecha_revision)
        self.assertEqual(self.client.post(url_revision, {
            "observaciones": "Sobrescribir revisión", "confirmar": "on",
        }).status_code, 400)
        informe.refresh_from_db()
        self.assertEqual(informe.observaciones_revision, "Consultar quién realizará los paseos.")
        self.solicitud.refresh_from_db()
        self.animal.refresh_from_db()
        self.assertEqual(self.solicitud.estado, "pendiente")
        self.assertEqual(self.animal.estado_disponibilidad, "disponible")
        self.assertFalse(Adopcion.objects.exists())
        self.assertFalse(self.solicitud.cambios_estado.exists())

    def test_integra_solicitud_real_informe_y_formalizacion(self):
        self.animal.estado_publicacion = "publicado"
        self.animal.save(update_fields=["estado_publicacion"])
        self.client.force_login(self.adoptante)
        self.assertRedirects(self.client.post(
            reverse("adopciones:solicitar", args=[self.animal.pk]),
            {"mensaje": "Nueva solicitud desde adopciones"},
        ), reverse("adopciones:inicio"))
        solicitud = SolicitudAdopcion.objects.latest("pk")
        self.assertEqual(solicitud.solicitante, self.adoptante)
        self.asignar_cuestionario(solicitud)
        self.enviar_respuestas(self.respuestas, solicitud)
        self.client.force_login(self.gestor)
        # Los formularios del recorrido compartido siguen admitiendo sus tres campos.
        self.client.post(reverse("idoneidad:evaluar", args=[solicitud.pk]), {
            "manejo": "Tranquila", "convivencia": "Dos adultos", "necesidades": "Paseos",
        })
        self.assertRedirects(self.client.post(
            reverse("idoneidad:generar", args=[solicitud.pk])
        ), reverse("idoneidad:home"))
        informe = InformeIdoneidad.objects.get(solicitud=solicitud)
        self.assertEqual(informe.snapshot_cuestionario["horarios"], self.respuestas["horarios"])
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado, "pendiente")
        for estado in ["en_revision", "aprobada"]:
            self.assertEqual(self.client.post(
                reverse("adopciones:cambiar", args=[solicitud.pk, estado])
            ).status_code, 302)
        self.assertEqual(self.client.post(
            reverse("adopciones:formalizar", args=[solicitud.pk])
        ).status_code, 302)
        self.assertEqual(Adopcion.objects.get().solicitud, solicitud)
        informe.refresh_from_db()
        self.assertEqual(informe.estado, "generado")
        self.assertEqual(informe.snapshot_cuestionario["horarios"], self.respuestas["horarios"])

    def test_otra_protectora_no_accede_a_datos_ni_acciones(self):
        cuestionario, evaluacion = self.crear_entradas()
        informe = generar_informe(self.solicitud, cuestionario, evaluacion)
        self.client.force_login(self.otro)
        respuesta = self.client.get(reverse("idoneidad:home"))
        self.assertNotContains(respuesta, "Luna")
        self.assertNotContains(respuesta, "Trabajo de 8 a 15")
        self.assertContains(respuesta, "Toby")
        for nombre in ["cuestionario", "evaluar", "generar"]:
            with self.subTest(nombre=nombre):
                self.assertEqual(self.client.post(self.url(nombre), self.respuestas).status_code, 404)
        revision = reverse("idoneidad:revisar", args=[informe.pk])
        self.assertEqual(self.client.get(revision).status_code, 404)
        self.assertEqual(self.client.post(revision, {"observaciones": "Ajena", "confirmar": "on"}).status_code, 404)
        informe.refresh_from_db()
        self.assertEqual(informe.estado, "generado")
        self.assertEqual(InformeIdoneidad.objects.count(), 1)
        self.assertEqual(EvaluacionComportamiento.objects.count(), 1)

    def test_adoptante_no_evalua_genera_ni_revisa(self):
        cuestionario, evaluacion = self.crear_entradas()
        informe = generar_informe(self.solicitud, cuestionario, evaluacion)
        self.client.force_login(self.adoptante)
        self.assertEqual(self.client.get(self.url("evaluar")).status_code, 404)
        self.assertEqual(self.client.post(self.url("evaluar"), self.observaciones).status_code, 404)
        self.assertEqual(self.client.post(self.url("generar")).status_code, 404)
        self.assertEqual(self.client.get(reverse("idoneidad:revisar", args=[informe.pk])).status_code, 404)
        self.client.force_login(self.gestor)
        self.assertEqual(self.client.get(self.url("cuestionario")).status_code, 404)
        self.client.force_login(self.otra_familia)
        self.assertEqual(self.client.post(self.url("cuestionario"), self.respuestas).status_code, 404)

    def test_formularios_invalidos_conservan_datos_y_errores(self):
        self.asignar_cuestionario()
        self.client.force_login(self.adoptante)
        respuesta = self.enviar_respuestas({"vivienda": "Mi piso"})
        self.assertContains(respuesta, "Mi piso")
        self.assertTrue(respuesta.context["form"].errors)
        self.assertFalse(CuestionarioAdoptante.objects.get().respuestas)
        respuesta = self.enviar_respuestas({**self.respuestas, "horarios": "x" * 251})
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(CuestionarioAdoptante.objects.get().respuestas)
        self.client.force_login(self.gestor)
        respuesta = self.client.post(self.url("evaluar"), {**self.observaciones, "compatibilidad_ninos": "inventado"})
        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(respuesta.context["form"].errors)
        self.assertFalse(EvaluacionComportamiento.objects.exists())

    def test_identificadores_se_asignan_en_el_servidor(self):
        self.asignar_cuestionario()
        self.client.force_login(self.adoptante)
        self.enviar_respuestas({**self.respuestas, "solicitud": self.otra_solicitud.pk})
        self.assertEqual(CuestionarioAdoptante.objects.get().solicitud, self.solicitud)
        self.client.force_login(self.gestor)
        self.client.post(self.url("evaluar"), {
            **self.observaciones, "animal": self.otro_animal.pk, "evaluador": self.otro.pk,
        })
        evaluacion = EvaluacionComportamiento.objects.get()
        self.assertEqual(evaluacion.animal, self.animal)
        self.assertEqual(evaluacion.evaluador, self.gestor)

    def test_utiliza_evaluacion_mas_reciente_y_conserva_informes(self):
        self.crear_entradas()
        ultima = EvaluacionComportamiento.objects.create(
            animal=self.animal, evaluador=self.gestor, observaciones={"necesidades": "Última evaluación"}
        )
        self.client.force_login(self.gestor)
        self.client.post(self.url("generar"))
        primer_informe = InformeIdoneidad.objects.get()
        self.assertEqual(primer_informe.evaluacion, ultima)
        self.assertEqual(primer_informe.resultado_estructurado["necesidades_observadas"], "Última evaluación")
        self.client.post(self.url("generar"))
        self.assertEqual(InformeIdoneidad.objects.count(), 2)
        primer_informe.refresh_from_db()
        self.assertEqual(primer_informe.estado, "generado")

    def test_get_no_genera_informes(self):
        self.crear_entradas()
        self.client.force_login(self.gestor)
        self.assertEqual(self.client.get(self.url("generar")).status_code, 405)
        self.assertFalse(InformeIdoneidad.objects.exists())

    def test_se_exige_login_y_csrf(self):
        for url in [reverse("idoneidad:home"), self.url("cuestionario"), self.url("evaluar"), self.url("generar")]:
            self.assertRedirects(self.client.get(url), f"{reverse('login')}?next={url}")
        protegido = Client(enforce_csrf_checks=True)
        protegido.force_login(self.gestor)
        self.assertEqual(protegido.post(self.url("generar")).status_code, 403)
        self.assertEqual(protegido.post(self.url("evaluar"), self.observaciones).status_code, 403)
        protegido.force_login(self.adoptante)
        self.assertEqual(protegido.post(self.url("cuestionario"), self.respuestas).status_code, 403)

    def test_login_con_perfil_incompleto_y_logout_vuelve_al_inicio(self):
        self.assertEqual(self.client.get(reverse("login")).status_code, 200)
        self.assertRedirects(self.client.post(reverse("login"), {
            "username": "familia", "password": "Prueba-PET-16", "next": reverse("idoneidad:home"),
        }), reverse("perfil"))
        self.assertRedirects(self.client.post(reverse("logout"), {"next": reverse("portada")}), reverse("portada"))

    def test_servicio_rechaza_entradas_de_otro_expediente(self):
        cuestionario, evaluacion = self.crear_entradas()
        with self.assertRaises(ValidationError):
            generar_informe(self.otra_solicitud, cuestionario, evaluacion)
        evaluacion.animal = self.otro_animal
        with self.assertRaises(ValidationError):
            generar_informe(self.solicitud, cuestionario, evaluacion)
        self.assertFalse(InformeIdoneidad.objects.exists())

    def test_panel_indica_entradas_pendientes(self):
        self.client.force_login(self.gestor)
        respuesta = self.client.get(reverse("idoneidad:home"))
        self.assertContains(respuesta, "Falta el cuestionario")
        self.assertContains(respuesta, "Falta la evaluación")
        self.crear_entradas()
        respuesta = self.client.get(reverse("idoneidad:home"))
        self.assertContains(respuesta, "Cuestionario completado")
        self.assertContains(respuesta, "Evaluación registrada")


class FormulariosJsonTests(DatosRecorridoIdoneo):
    def respuestas_para(self, formulario):
        respuestas = {}
        for pregunta in formulario["preguntas"]:
            if pregunta["tipo"] == "numero":
                respuestas[pregunta["id"]] = 3
            elif pregunta["tipo"] == "opcion":
                respuestas[pregunta["id"]] = pregunta["opciones"][0]["valor"]
            else:
                respuestas[pregunta["id"]] = self.respuestas.get(pregunta["id"], "Plan acordado con la protectora.")
        return respuestas

    def test_catalogo_carga_las_especies_configuradas_y_sus_formularios(self):
        catalogo = catalogo_especies()
        self.assertEqual({e["id"] for e in catalogo}, {codigo for codigo, _ in opciones_especie()})
        for especie in catalogo:
            niveles = [f["nivel"] for f in especie["formularios"]]
            self.assertEqual(niveles, sorted(niveles))
            for plantilla in especie["formularios"]:
                with self.subTest(plantilla=plantilla["id"]):
                    self.assertEqual(plantilla["especie"], especie["id"])
                    self.assertEqual(json.loads(json.dumps(plantilla)), plantilla)
                    datos = {**self.respuestas_para(plantilla), "version_asignacion": "prueba"}
                    form = CuestionarioForm(datos, formulario=plantilla, version_asignacion="prueba")
                    self.assertTrue(form.is_valid(), form.errors)
                    self.assertNotIn("version_asignacion", form.cleaned_data)

    def test_catalogo_por_especie_y_asignacion_desde_adopciones(self):
        self.client.force_login(self.gestor)
        self.assertContains(self.client.get(reverse("idoneidad:especies")), "Perro")
        pagina = self.client.get(reverse("idoneidad:formularios_especie", args=["gato"]))
        self.assertContains(pagina, "Especializado")
        self.assertContains(pagina, "areneros")
        self.assertNotContains(pagina, "paseos")
        self.assertEqual(self.client.get(reverse("idoneidad:formularios_especie", args=["inexistente"])).status_code, 404)
        self.assertContains(self.client.get(reverse("adopciones:inicio")), self.url("asignar"))
        pagina = self.client.get(self.url("asignar"))
        self.assertContains(pagina, "perro-especializado")
        self.assertNotContains(pagina, "gato-basico")
        self.assertFalse(CuestionarioAdoptante.objects.exists())
        self.assertRedirects(self.client.post(self.url("asignar"), {
            "formulario_id": "perro-inicial", "asignado_por": self.otro.pk,
        }), reverse("idoneidad:home"))
        cuestionario = CuestionarioAdoptante.objects.get()
        self.assertEqual(cuestionario.formulario["nivel"], 2)
        self.assertEqual(cuestionario.asignado_por, self.gestor)
        self.assertIsNone(cuestionario.fecha_envio)
        self.assertFalse(cuestionario.completado)
        self.client.force_login(self.adoptante)
        self.assertContains(self.client.get(reverse("adopciones:inicio")), "Perros · Inicial")
        self.assertContains(self.client.get(self.url("cuestionario")), "salidas diarias")

    def test_permisos_impiden_asignar_a_otras_protectoras_o_por_adoptante(self):
        for usuario in (self.otro, self.adoptante, self.otra_familia):
            self.client.force_login(usuario)
            self.assertEqual(self.client.get(self.url("asignar")).status_code, 404)
            self.assertEqual(self.client.post(self.url("asignar"), {"formulario_id": "perro-basico"}).status_code, 404)
        with self.assertRaises(ValidationError):
            asignar_formulario(self.solicitud, formularios_por_especie("perro")[0], self.otro)
        self.assertFalse(CuestionarioAdoptante.objects.exists())

    def test_rechaza_formularios_de_otra_especie_y_ids_manipulados(self):
        self.client.force_login(self.gestor)
        for identificador in ("gato-basico", "../../config/settings.py", "inexistente"):
            respuesta = self.client.post(self.url("asignar"), {"formulario_id": identificador})
            self.assertEqual(respuesta.status_code, 200)
            self.assertTrue(respuesta.context["form"].errors)
        with self.assertRaises(ValidationError):
            asignar_formulario(self.solicitud, formularios_por_especie("gato")[0], self.gestor)
        self.assertFalse(CuestionarioAdoptante.objects.exists())

    def test_no_responde_ni_genera_informe_sin_asignacion_o_con_asignacion_vacia(self):
        self.client.force_login(self.adoptante)
        self.assertContains(self.client.get(self.url("cuestionario")), "todavía no te ha asignado")
        self.assertEqual(self.client.post(self.url("cuestionario"), self.respuestas).status_code, 400)
        self.assertFalse(CuestionarioAdoptante.objects.exists())
        cuestionario = self.asignar_cuestionario()
        self.client.force_login(self.gestor)
        self.client.post(self.url("evaluar"), self.observaciones)
        self.assertEqual(self.client.post(self.url("generar")).status_code, 400)
        with self.assertRaises(ValidationError):
            generar_informe(self.solicitud, cuestionario, EvaluacionComportamiento.objects.get())
        self.assertFalse(InformeIdoneidad.objects.exists())

    def test_respuestas_dinamicas_validan_tipos_rangos_y_obligatoriedad(self):
        cuestionario = self.asignar_cuestionario(nivel=2)
        self.client.force_login(self.adoptante)
        datos = self.respuestas_para(cuestionario.formulario)
        for cambios in ({"paseos_diarios": -1}, {"paseos_diarios": "tres"}, {"educacion": "inventado"}, {"educacion": ""}):
            respuesta = self.enviar_respuestas({**datos, **cambios})
            self.assertTrue(respuesta.context["form"].errors)
            cuestionario.refresh_from_db()
            self.assertFalse(cuestionario.respuestas)
        self.assertRedirects(self.enviar_respuestas({**datos, "formulario_id": "gato-especializado"}), reverse("idoneidad:home"))
        cuestionario.refresh_from_db()
        self.assertEqual(cuestionario.respuestas, datos)
        self.assertIsInstance(cuestionario.respuestas["paseos_diarios"], int)
        self.assertEqual(cuestionario.formulario["id"], "perro-inicial")
        self.assertIsNotNone(cuestionario.fecha_envio)

    def test_reasignacion_archiva_respuestas_y_conserva_informe_y_estado(self):
        cuestionario = self.asignar_cuestionario()
        self.client.force_login(self.adoptante)
        self.enviar_respuestas(self.respuestas)
        self.client.force_login(self.gestor)
        self.client.post(self.url("evaluar"), self.observaciones)
        self.client.post(self.url("generar"))
        informe = InformeIdoneidad.objects.get()
        self.assertEqual(informe.snapshot_formulario, cuestionario.formulario)
        copia = deepcopy(informe.snapshot_formulario)
        respuesta = self.client.post(self.url("asignar"), {"formulario_id": "perro-avanzado"})
        self.assertContains(respuesta, "Confirma el cambio")
        cuestionario.refresh_from_db()
        self.assertEqual(cuestionario.respuestas, self.respuestas)
        self.assertRedirects(self.client.post(self.url("asignar"), {
            "formulario_id": "perro-avanzado", "confirmar_reasignacion": "on",
        }), reverse("idoneidad:home"))
        cuestionario.refresh_from_db()
        informe.refresh_from_db()
        self.assertEqual(cuestionario.historial[0]["respuestas"], self.respuestas)
        self.assertEqual(cuestionario.historial[0]["formulario"], copia)
        self.assertEqual(informe.snapshot_formulario, copia)
        self.assertEqual(informe.snapshot_cuestionario, self.respuestas)
        self.assertFalse(cuestionario.completado)
        self.assertIsNone(cuestionario.fecha_envio)
        self.assertEqual(self.client.post(self.url("generar")).status_code, 400)
        self.assertContains(self.client.get(self.url("asignar")), "Trabajo de 8 a 15")
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, "pendiente")

    def test_reasignar_misma_plantilla_no_borra_las_respuestas(self):
        cuestionario = self.asignar_cuestionario()
        self.client.force_login(self.adoptante)
        self.enviar_respuestas(self.respuestas)
        resultado = self.asignar_cuestionario()
        self.assertEqual(resultado.version_asignacion, cuestionario.version_asignacion)
        self.assertEqual(resultado.respuestas, self.respuestas)
        self.assertFalse(resultado.historial)

    def test_envio_antiguo_se_rechaza_tras_cambiar_la_asignacion(self):
        antiguo = self.asignar_cuestionario()
        actual = self.asignar_cuestionario(nivel=2)
        self.client.force_login(self.adoptante)
        respuesta = self.client.post(self.url("cuestionario"), {
            **self.respuestas_para(actual.formulario), "version_asignacion": antiguo.version_asignacion,
        })
        self.assertContains(respuesta, "ha cambiado el formulario")
        actual.refresh_from_db()
        self.assertFalse(actual.respuestas)

    def test_editar_catalogo_no_cambia_un_formulario_ya_asignado(self):
        cuestionario = self.asignar_cuestionario()
        nueva = deepcopy(cuestionario.formulario)
        nueva["version"] = 2
        nueva["preguntas"][0]["etiqueta"] = "Pregunta cambiada en el catálogo"
        self.client.force_login(self.adoptante)
        with patch("apps.idoneo.forms.formularios_por_especie", return_value=[nueva]):
            respuesta = self.client.get(self.url("cuestionario"))
            self.assertNotContains(respuesta, "Pregunta cambiada")
            self.assertRedirects(self.enviar_respuestas(self.respuestas), reverse("idoneidad:home"))
        cuestionario.refresh_from_db()
        self.assertEqual(cuestionario.formulario["version"], 1)

    def test_cambio_de_especie_bloquea_respuesta_e_informe_incompatibles(self):
        self.asignar_cuestionario()
        self.animal.especie = "gato"
        self.animal.save(update_fields=["especie"])
        self.client.force_login(self.adoptante)
        self.assertEqual(self.client.get(self.url("cuestionario")).status_code, 400)
        self.assertEqual(self.enviar_respuestas(self.respuestas).status_code, 400)

    def test_cuestionarios_anteriores_siguen_editables_y_se_archivan_al_asignar(self):
        cuestionario, _ = self.crear_entradas()
        self.client.force_login(self.adoptante)
        self.assertContains(self.client.get(self.url("cuestionario")), "Trabajo de 8 a 15")
        self.assertRedirects(self.enviar_respuestas(self.respuestas), reverse("idoneidad:home"))
        asignado = asignar_formulario(self.solicitud, formularios_por_especie("perro")[0], self.gestor, True)
        self.assertEqual(asignado.pk, cuestionario.pk)
        self.assertEqual(asignado.historial[0]["respuestas"], self.respuestas)
        self.assertEqual(asignado.historial[0]["formulario"], {})

    def test_no_admite_preguntas_duplicadas_ni_campos_reservados(self):
        for identificador in ("vivienda", "version_asignacion"):
            plantilla = formularios_por_especie("perro")[0]
            plantilla["preguntas"][1]["id"] = identificador
            with self.assertRaises(ImproperlyConfigured):
                validar_formulario(plantilla)

    def test_asignar_exige_login_y_csrf(self):
        self.assertRedirects(self.client.get(self.url("asignar")), f"{reverse('login')}?next={self.url('asignar')}")
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.gestor)
        self.assertEqual(cliente.post(self.url("asignar"), {"formulario_id": "perro-basico"}).status_code, 403)


class DatosIdoneoTests(TestCase):
    def test_comando_repetido_conserva_datos_y_contrasenas(self):
        salida = StringIO()
        call_command("datos_idoneo", stdout=salida)
        usuario = get_user_model().objects.get(username="idoneo_adoptante")
        self.assertTrue(usuario.check_password("Aula-PET-16"))
        usuario.set_password("Cambiada-16")
        usuario.save()
        solicitud = SolicitudAdopcion.objects.get()
        cuestionario = CuestionarioAdoptante.objects.create(solicitud=solicitud, respuestas={"vivienda": "Mi casa"})
        call_command("datos_idoneo", stdout=salida)
        usuario.refresh_from_db()
        cuestionario.refresh_from_db()
        self.assertTrue(usuario.check_password("Cambiada-16"))
        self.assertEqual(cuestionario.respuestas, {"vivienda": "Mi casa"})
        self.assertEqual(get_user_model().objects.count(), 3)
        self.assertEqual(Protectora.objects.count(), 2)
        self.assertEqual(SolicitudAdopcion.objects.count(), 1)


class MigracionIdoneoTests(TransactionTestCase):
    def test_conserva_entradas_e_informes_al_migrar_y_revertir(self):
        anterior = [("idoneo", "0001_initial")]
        actual = [("idoneo", "0003_formularios_por_especie")]
        ejecutor = MigrationExecutor(connection)
        ejecutor.migrate(anterior)
        try:
            apps = ejecutor.loader.project_state(anterior).apps
            usuario = apps.get_model("accounts", "User").objects.create(
                username="historico", fecha_nacimiento="1998-01-01"
            )
            protectora = apps.get_model("protectora", "Protectora").objects.create(nombre="Historica")
            animal = apps.get_model("protectora", "Animal").objects.create(
                protectora_id=protectora.pk, nombre="Luna", especie="perro", tamano="mediano"
            )
            solicitud = apps.get_model("adopciones", "SolicitudAdopcion").objects.create(
                animal_id=animal.pk, solicitante_id=usuario.pk, mensaje="Solicitud anterior"
            )
            cuestionario = apps.get_model("idoneo", "CuestionarioAdoptante").objects.create(
                solicitud_id=solicitud.pk, respuestas={"horarios": "Por la tarde"},
            )
            evaluacion = apps.get_model("idoneo", "EvaluacionComportamiento").objects.create(
                animal_id=animal.pk, evaluador_id=usuario.pk, observaciones={"manejo": "Tranquila"}
            )
            copia = {"horarios": "Horario antiguo"}
            informe = apps.get_model("idoneo", "InformeIdoneidad").objects.create(
                solicitud_id=solicitud.pk, cuestionario_id=cuestionario.pk,
                evaluacion_id=evaluacion.pk, snapshot_cuestionario=copia,
                resultado_estructurado={"origen": "Ejercicio de aula"}, estado="generado",
            )
            ejecutor = MigrationExecutor(connection)
            ejecutor.migrate(actual)
            apps = ejecutor.loader.project_state(actual).apps
            guardado = apps.get_model("idoneo", "InformeIdoneidad").objects.get(pk=informe.pk)
            self.assertEqual(guardado.snapshot_cuestionario, copia)
            self.assertEqual(guardado.snapshot_formulario, {})
            self.assertEqual(guardado.estado, "generado")
            self.assertIsNone(guardado.revisor_id)
            self.assertIsNone(guardado.fecha_revision)
            self.assertEqual(apps.get_model("idoneo", "CuestionarioAdoptante").objects.get(pk=cuestionario.pk).respuestas["horarios"], "Por la tarde")
            actualizado = apps.get_model("idoneo", "CuestionarioAdoptante").objects.get(pk=cuestionario.pk)
            self.assertEqual(actualizado.formulario, {})
            self.assertEqual(actualizado.historial, [])
            self.assertEqual(actualizado.fecha_envio, cuestionario.fecha_envio)
            self.assertEqual(apps.get_model("idoneo", "EvaluacionComportamiento").objects.get(pk=evaluacion.pk).compatibilidad_ninos, "sin_evaluar")
            ejecutor = MigrationExecutor(connection)
            ejecutor.migrate(anterior)
            apps = ejecutor.loader.project_state(anterior).apps
            self.assertEqual(apps.get_model("idoneo", "InformeIdoneidad").objects.get(pk=informe.pk).snapshot_cuestionario, copia)
            self.assertEqual(apps.get_model("idoneo", "EvaluacionComportamiento").objects.get(pk=evaluacion.pk).observaciones, {"manejo": "Tranquila"})
        finally:
            ejecutor = MigrationExecutor(connection)
            ejecutor.migrate(ejecutor.loader.graph.leaf_nodes())

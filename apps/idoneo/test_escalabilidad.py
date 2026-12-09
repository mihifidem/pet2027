import json
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.exceptions import ImproperlyConfigured
from django.core.management import call_command
from django.core.management.base import CommandError
from django.urls import reverse

from apps.adopciones.models import SolicitudAdopcion
from apps.buscador.forms import Filtros
from apps.protectora.especies import cargar_especies, opciones_especie
from apps.protectora.forms import AnimalForm
from apps.protectora.models import Animal

from .catalogo import catalogo_especies, formularios_por_especie
from .models import CuestionarioAdoptante, InformeIdoneidad
from .tests import DatosRecorridoIdoneo


class CatalogoEscalableTests(DatosRecorridoIdoneo):
    def setUp(self):
        super().setUp()
        self.plantilla_original = formularios_por_especie("perro")[0]
        temporal = TemporaryDirectory(prefix="pet-catalogo-")
        self.addCleanup(temporal.cleanup)
        self.raiz = Path(temporal.name)
        self.archivo_especies = self.raiz / "especies.json"
        self.directorio = self.raiz / "formularios"
        self.directorio.mkdir()
        self.configuracion = {"especies": cargar_especies()}
        self.guardar_especies()
        for ruta, valor in (
            ("apps.protectora.especies.ARCHIVO_ESPECIES", self.archivo_especies),
            ("apps.idoneo.catalogo.DIRECTORIO_FORMULARIOS", self.directorio),
            ("apps.idoneo.management.commands.validar_formularios.DIRECTORIO_FORMULARIOS", self.directorio),
        ):
            parche = patch(ruta, valor)
            parche.start()
            self.addCleanup(parche.stop)

    def guardar_especies(self):
        self.archivo_especies.write_text(json.dumps(self.configuracion, ensure_ascii=False), encoding="utf-8")

    def registrar_conejo(self):
        self.configuracion["especies"].append({"id": "conejo", "nombre": "Conejo"})
        self.guardar_especies()

    def crear_formulario(self, especie="conejo", identificador="conejo-preparacion", nivel=1, dificultad="Preparación"):
        formulario = deepcopy(self.plantilla_original)
        formulario.update({
            "id": identificador, "especie": especie, "nivel": nivel,
            "dificultad": dificultad, "nombre": f"{especie.capitalize()} · {dificultad}",
            "preguntas": [{
                "id": "alojamiento", "etiqueta": "¿Cómo prepararás su alojamiento?",
                "tipo": "texto", "obligatoria": True, "max_longitud": 500,
            }],
        })
        carpeta = self.directorio / especie
        carpeta.mkdir(exist_ok=True)
        (carpeta / f"{identificador}.json").write_text(json.dumps(formulario, ensure_ascii=False), encoding="utf-8")
        return formulario

    def test_nueva_especie_aparece_en_modelos_formularios_y_buscador_sin_migraciones(self):
        self.assertNotIn("conejo", dict(Filtros().fields["especie"].choices))
        self.registrar_conejo()
        self.assertIn(("conejo", "Conejo"), opciones_especie())
        self.assertIn(("conejo", "Conejo"), list(AnimalForm().fields["especie"].choices))
        self.assertIn(("conejo", "Conejo"), list(Filtros().fields["especie"].choices))
        self.client.force_login(self.gestor)
        respuesta = self.client.post(reverse("protectora:editar", args=[self.protectora.pk]), {
            "nombre": "Copito", "especie": "conejo", "tamano": "pequeno",
            "descripcion": "Conejo del catálogo ampliado.", "sexo": "desconocido",
            "compatibilidad_ninos": "sin_evaluar", "compatibilidad_animales": "sin_evaluar",
        })
        self.assertRedirects(respuesta, reverse("protectora:inicio"))
        animal = Animal.objects.get(nombre="Copito")
        animal.full_clean()
        self.assertEqual(animal.get_especie_display(), "Conejo")
        animal.estado_publicacion = "publicado"
        animal.save(update_fields=["estado_publicacion"])
        self.assertContains(self.client.get(reverse("buscador:inicio"), {"especie": "conejo"}), "Copito")
        salida = StringIO()
        call_command("makemigrations", "protectora", check=True, dry_run=True, stdout=salida)
        self.assertIn("No changes detected", salida.getvalue())

    def test_especie_nueva_completa_asignacion_respuesta_e_informe(self):
        self.registrar_conejo()
        plantilla = self.crear_formulario(nivel=6, dificultad="Cuidados especiales")
        self.animal.especie = "conejo"
        self.animal.save(update_fields=["especie"])
        self.client.force_login(self.gestor)
        self.assertContains(self.client.get(reverse("idoneidad:especies")), "Conejo")
        pagina = self.client.get(reverse("idoneidad:formularios_especie", args=["conejo"]))
        self.assertContains(pagina, "Cuidados especiales")
        self.assertContains(self.client.get(self.url("asignar")), "conejo-preparacion")
        self.assertRedirects(self.client.post(self.url("asignar"), {
            "formulario_id": "conejo-preparacion",
        }), reverse("idoneidad:home"))
        self.client.force_login(self.adoptante)
        pagina = self.client.get(self.url("cuestionario"))
        self.assertContains(pagina, "Nivel 6")
        self.assertNotContains(pagina, "de 5")
        self.assertNotContains(pagina, 'name="vivienda"')
        respuestas = {"alojamiento": "Un espacio preparado según sus necesidades."}
        self.assertRedirects(self.enviar_respuestas(respuestas), reverse("idoneidad:home"))
        self.client.force_login(self.gestor)
        self.client.post(self.url("evaluar"), self.observaciones)
        self.assertRedirects(self.client.post(self.url("generar")), reverse("idoneidad:home"))
        informe = InformeIdoneidad.objects.get()
        self.assertEqual(informe.snapshot_formulario, plantilla)
        self.assertEqual(informe.snapshot_cuestionario, respuestas)
        self.assertEqual(informe.resultado_estructurado["formulario"]["especie"], "conejo")

    def test_permite_cantidades_variables_niveles_superiores_y_variantes_del_mismo_nivel(self):
        self.registrar_conejo()
        self.crear_formulario(identificador="conejo-general", nivel=2, dificultad="Rutinas")
        self.crear_formulario(identificador="conejo-interior", nivel=2, dificultad="Hogar interior")
        for nivel in range(3, 10):
            self.crear_formulario(identificador=f"conejo-nivel-{nivel}", nivel=nivel, dificultad=f"Preparación {nivel}")
        formularios = formularios_por_especie("conejo")
        self.assertEqual(len(formularios), 9)
        self.assertEqual([f["nivel"] for f in formularios], [2, 2, 3, 4, 5, 6, 7, 8, 9])
        self.client.force_login(self.gestor)
        pagina = self.client.get(reverse("idoneidad:formularios_especie", args=["conejo"]))
        self.assertContains(pagina, "Nivel 9")
        self.assertContains(pagina, "Hogar interior")

    def test_nuevo_json_aparece_en_especie_existente_sin_reiniciar(self):
        self.crear_formulario(especie="perro", identificador="perro-rutinas", nivel=1)
        self.assertEqual(len(formularios_por_especie("perro")), 1)
        self.crear_formulario(especie="perro", identificador="perro-rescate", nivel=7, dificultad="Rescate")
        self.assertEqual(len(formularios_por_especie("perro")), 2)
        self.client.force_login(self.gestor)
        self.assertContains(self.client.get(self.url("asignar")), "perro-rescate")

    def test_especie_sin_formularios_se_muestra_sin_permitir_asignar(self):
        self.registrar_conejo()
        self.animal.especie = "conejo"
        self.animal.save(update_fields=["especie"])
        self.assertEqual(next(e for e in catalogo_especies() if e["id"] == "conejo")["formularios"], [])
        self.client.force_login(self.gestor)
        pagina = self.client.get(self.url("asignar"))
        self.assertContains(pagina, "No hay formularios disponibles")
        self.assertNotContains(pagina, "Asignar formulario al solicitante")
        self.client.post(self.url("asignar"), {"formulario_id": "perro-basico"})
        self.assertFalse(CuestionarioAdoptante.objects.exists())

    def test_los_json_asignados_siguen_legibles_al_cambiar_el_catalogo(self):
        self.registrar_conejo()
        plantilla = self.crear_formulario()
        self.animal.especie = "conejo"
        self.animal.save(update_fields=["especie"])
        self.client.force_login(self.gestor)
        self.client.post(self.url("asignar"), {"formulario_id": plantilla["id"]})
        self.configuracion["especies"] = [e for e in self.configuracion["especies"] if e["id"] != "conejo"]
        self.guardar_especies()
        self.client.force_login(self.adoptante)
        self.assertContains(self.client.get(self.url("cuestionario")), plantilla["preguntas"][0]["etiqueta"])
        self.assertRedirects(self.enviar_respuestas({"alojamiento": "Espacio preparado."}), reverse("idoneidad:home"))

    def test_validacion_detecta_codigos_duplicados_y_rutas_invalidas(self):
        inicial = deepcopy(self.configuracion)
        for codigo in ("../conejo", "Conejo", "", "x" * 21, "perro"):
            with self.subTest(codigo=codigo):
                self.configuracion = deepcopy(inicial)
                self.configuracion["especies"].append({"id": codigo, "nombre": "Prueba"})
                self.guardar_especies()
                with self.assertRaises(ImproperlyConfigured):
                    cargar_especies()
        self.assertEqual(formularios_por_especie("../../config"), [])

    def test_comando_valida_y_detecta_especies_sin_registrar_y_formularios_inconsistentes(self):
        self.registrar_conejo()
        self.crear_formulario()
        salida = StringIO()
        call_command("validar_formularios", stdout=salida)
        self.assertIn("conejo): 1 formularios", salida.getvalue())
        self.crear_formulario(especie="desconocida", identificador="desconocida-basico")
        with self.assertRaisesMessage(CommandError, "no está registrada"):
            call_command("validar_formularios", stdout=StringIO())

    def test_formularios_de_especie_incorrecta_se_rechazan(self):
        self.registrar_conejo()
        formulario = self.crear_formulario()
        formulario["especie"] = "gato"
        (self.directorio / "conejo/conejo-preparacion.json").write_text(json.dumps(formulario), encoding="utf-8")
        with self.assertRaises(ImproperlyConfigured):
            formularios_por_especie("conejo")

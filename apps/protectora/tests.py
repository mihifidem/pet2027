from django.apps import apps
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import TestCase
from django.urls import reverse

from apps.adopciones.models import Adopcion, SolicitudAdopcion

from .models import Animal, FotoAnimal, MiembroProtectora, Protectora
from .signals import GRUPO_MIEMBROS, integrar_miembros_existentes


class MiembrosProtectoraTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = get_user_model().objects.create_user(
            username="centro", fecha_nacimiento="2000-01-01"
        )
        cls.otro_usuario = get_user_model().objects.create_user(
            username="otrocentro", fecha_nacimiento="2000-01-01"
        )
        cls.nuevo_usuario = get_user_model().objects.create_user(
            username="colaborador", fecha_nacimiento="2000-01-01"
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
            protectora=cls.centro, usuario=cls.usuario
        )
        MiembroProtectora.objects.create(
            protectora=cls.otro_centro, usuario=cls.otro_usuario
        )
        cls.animal = Animal.objects.create(
            protectora=cls.centro, nombre="Luna", especie="perro",
            tamano="pequeno", descripcion="Animal de aula",
        )
        cls.otro_animal = Animal.objects.create(
            protectora=cls.otro_centro, nombre="Sol", especie="perro",
            tamano="pequeno", descripcion="Animal de aula",
        )
        cls.foto = FotoAnimal.objects.create(
            animal=cls.animal, imagen="aula.png", texto_alternativo="Luna"
        )
        cls.otra_foto = FotoAnimal.objects.create(
            animal=cls.otro_animal, imagen="otra.png", texto_alternativo="Sol"
        )

    def setUp(self):
        self.client.force_login(self.usuario)

    def test_alta_concede_permisos_sin_acceso_al_admin(self):
        self.usuario.refresh_from_db()
        self.assertFalse(self.usuario.is_staff)
        self.assertFalse(self.usuario.is_superuser)
        self.assertTrue(self.usuario.has_perm("protectora.gestionar_protectora"))
        self.assertFalse(self.usuario.has_perm("protectora.change_protectora"))
        self.assertFalse(self.usuario.has_perm("protectora.change_animal"))
        respuesta = self.client.get(reverse("admin:index"))
        self.assertRedirects(
            respuesta, reverse("admin:login") + "?next=" + reverse("admin:index"),
            fetch_redirect_response=False,
        )

    def test_permisos_se_retiran_solo_con_la_ultima_pertenencia(self):
        grupo_otro = Group.objects.create(name="Otro grupo")
        self.usuario.groups.add(grupo_otro)
        self.usuario.is_staff = True
        self.usuario.save(update_fields=["is_staff"])
        segunda = MiembroProtectora.objects.create(
            protectora=self.otro_centro, usuario=self.usuario
        )
        self.miembro.delete()
        self.assertTrue(self.usuario.groups.filter(name=GRUPO_MIEMBROS).exists())
        segunda.delete()
        self.assertFalse(self.usuario.groups.filter(name=GRUPO_MIEMBROS).exists())
        self.assertTrue(self.usuario.groups.filter(pk=grupo_otro.pk).exists())
        self.usuario.refresh_from_db()
        self.assertTrue(self.usuario.is_staff)

    def test_reasignacion_y_miembros_existentes_sincronizan_grupo(self):
        self.miembro.usuario = self.nuevo_usuario
        self.miembro.save()
        self.assertFalse(self.usuario.groups.filter(name=GRUPO_MIEMBROS).exists())
        self.assertTrue(self.nuevo_usuario.groups.filter(name=GRUPO_MIEMBROS).exists())
        self.nuevo_usuario.groups.clear()
        integrar_miembros_existentes(
            sender=apps.get_app_config("protectora"), using="default"
        )
        self.assertTrue(self.nuevo_usuario.groups.filter(name=GRUPO_MIEMBROS).exists())

    def test_panel_gestiona_miembros_y_rechaza_duplicados(self):
        ruta = reverse("protectora:miembros", args=[self.centro.pk])
        respuesta = self.client.post(ruta, {
            "usuario": self.nuevo_usuario.username, "rol": "responsable",
            "protectora": self.otro_centro.pk,
        })
        self.assertRedirects(respuesta, ruta)
        miembro = MiembroProtectora.objects.get(usuario=self.nuevo_usuario)
        self.assertEqual(miembro.protectora, self.centro)
        self.assertEqual(miembro.rol, "responsable")
        self.assertContains(
            self.client.post(ruta, {
                "usuario": self.nuevo_usuario.username, "rol": "colaborador",
            }),
            "Esta cuenta ya es miembro",
        )
        self.assertContains(
            self.client.post(ruta, {"usuario": "inexistente", "rol": "colaborador"}),
            "No existe una cuenta",
        )
        self.client.post(
            reverse("protectora:editar_miembro", args=[miembro.pk]),
            {"rol": "colaborador"},
        )
        miembro.refresh_from_db()
        self.assertEqual(miembro.rol, "colaborador")
        self.assertEqual(
            self.client.get(reverse("protectora:eliminar_miembro", args=[miembro.pk])).status_code,
            405,
        )
        self.client.post(reverse("protectora:eliminar_miembro", args=[miembro.pk]))
        self.assertFalse(self.nuevo_usuario.groups.filter(name=GRUPO_MIEMBROS).exists())

    def test_otras_protectoras_no_son_accesibles_aun_con_permisos(self):
        rutas = [
            ("miembros", [self.otro_centro.pk]),
            ("editar_protectora", [self.otro_centro.pk]),
            ("editar", [self.otro_centro.pk, self.otro_animal.pk]),
            ("editar_miembro", [
                MiembroProtectora.objects.get(usuario=self.otro_usuario).pk
            ]),
            ("eliminar_miembro", [
                MiembroProtectora.objects.get(usuario=self.otro_usuario).pk
            ]),
            ("eliminar_animal", [self.otro_animal.pk]),
            ("eliminar_foto", [self.otra_foto.pk]),
            ("editar_foto", [self.animal.pk, self.otra_foto.pk]),
        ]
        for nombre, argumentos in rutas:
            with self.subTest(ruta=nombre):
                self.assertEqual(
                    self.client.post(
                        reverse("protectora:" + nombre, args=argumentos)
                    ).status_code,
                    404,
                )
        self.assertTrue(Animal.objects.filter(pk=self.otro_animal.pk).exists())
        self.assertTrue(FotoAnimal.objects.filter(pk=self.otra_foto.pk).exists())
        self.assertNotContains(self.client.get(reverse("protectora:inicio")), "Patitas")

    def test_panel_muestra_fotos_de_sus_animales(self):
        Animal.objects.create(
            protectora=self.centro, nombre="Sin fotos", especie="gato",
            tamano="pequeno", descripcion="Animal de aula",
        )
        respuesta = self.client.get(reverse("protectora:inicio"))
        self.assertContains(respuesta, '<details class="photo-accordion" name="fotos-animales">', count=1)
        self.assertContains(respuesta, "<summary>Fotos (1)</summary>")
        self.assertContains(respuesta, f'src="{self.foto.imagen.url}"')
        self.assertContains(respuesta, f'alt="{self.foto.texto_alternativo}"')
        self.assertContains(
            respuesta, reverse("protectora:editar_foto", args=[self.animal.pk, self.foto.pk])
        )
        self.assertContains(respuesta, reverse("protectora:eliminar_foto", args=[self.foto.pk]))
        self.assertNotContains(respuesta, self.otra_foto.imagen.url)

    def test_panel_edita_y_elimina_sus_animales_y_fotos(self):
        respuesta = self.client.post(
            reverse("protectora:editar", args=[self.centro.pk]),
            {
                "nombre": "Nueva", "especie": "perro", "tamano": "pequeno",
                "descripcion": "Ficha de aula", "sexo": "desconocido",
                "compatibilidad_ninos": "sin_evaluar",
                "compatibilidad_animales": "sin_evaluar",
                "protectora": self.otro_centro.pk,
            },
        )
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Animal.objects.get(nombre="Nueva").protectora, self.centro)
        respuesta = self.client.post(
            reverse("protectora:editar_foto", args=[self.animal.pk, self.foto.pk]),
            {"texto_alternativo": "Foto actualizada", "orden": 1},
        )
        self.assertEqual(respuesta.status_code, 302)
        self.foto.refresh_from_db()
        self.assertEqual(self.foto.texto_alternativo, "Foto actualizada")
        for nombre, pk in (
            ("eliminar_foto", self.foto.pk), ("eliminar_animal", self.animal.pk)
        ):
            ruta = reverse("protectora:" + nombre, args=[pk])
            self.assertEqual(self.client.get(ruta).status_code, 405)
            self.assertEqual(self.client.post(ruta).status_code, 302)
        self.assertFalse(Animal.objects.filter(pk=self.animal.pk).exists())
        self.assertFalse(FotoAnimal.objects.filter(pk=self.foto.pk).exists())

    def test_adopcion_impide_eliminar_animal_con_error_explicito(self):
        solicitud = SolicitudAdopcion.objects.create(
            animal=self.animal, solicitante=self.nuevo_usuario, mensaje="Solicitud"
        )
        Adopcion.objects.create(animal=self.animal, solicitud=solicitud)
        respuesta = self.client.post(
            reverse("protectora:eliminar_animal", args=[self.animal.pk])
        )
        self.assertContains(respuesta, "No se puede eliminar", status_code=400)
        self.assertTrue(Animal.objects.filter(pk=self.animal.pk).exists())


class CrearProtectoraAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser(
            username="admin", email="admin@example.test",
            password="ClaveDePrueba!2026", fecha_nacimiento="2000-01-01",
        )
        cls.staff = get_user_model().objects.create_user(
            username="staff", is_staff=True, fecha_nacimiento="2000-01-01",
        )
        cls.usuario = get_user_model().objects.create_user(
            username="usuario", fecha_nacimiento="2000-01-01",
        )
        cls.usuario.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="protectora", codename="add_protectora",
            )
        )

    def test_admin_puede_crear_protectora_desde_el_panel(self):
        self.client.force_login(self.admin)
        ruta = reverse("admin:protectora_protectora_add")
        self.assertContains(self.client.get(reverse("protectora:inicio")), ruta)
        respuesta = self.client.post(ruta, {
            "nombre": "Nueva protectora", "localidad": "Madrid",
            "provincia": "Madrid", "contacto_publico": "Contacto de prueba",
            "activa": "on",
        })
        self.assertEqual(respuesta.status_code, 302)
        self.assertTrue(Protectora.objects.filter(nombre="Nueva protectora").exists())

    def test_sin_acceso_o_permiso_no_muestra_ni_permite_crear(self):
        ruta = reverse("admin:protectora_protectora_add")
        for usuario in (self.staff, self.usuario):
            with self.subTest(usuario=usuario.username):
                self.client.force_login(usuario)
                self.assertNotContains(self.client.get(reverse("protectora:inicio")), ruta)
                respuesta = self.client.post(ruta, {
                    "nombre": "No autorizada", "localidad": "Madrid",
                    "provincia": "Madrid", "contacto_publico": "Contacto de prueba",
                })
                self.assertIn(respuesta.status_code, (302, 403))
                self.assertFalse(Protectora.objects.filter(nombre="No autorizada").exists())

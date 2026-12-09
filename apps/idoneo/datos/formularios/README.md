# Formularios de idoneidad

Cada carpeta corresponde a una especie del catálogo común `apps/protectora/datos/especies.json`. La configuración inicial incluye `perro`, `gato` y `otro`, con cinco formularios de ejemplo por especie. Se pueden añadir especies, formularios y niveles sin modificar código Python. En `otro` se pide indicar la especie concreta.

Las preguntas son una propuesta editable para el ejercicio. La dificultad aumenta la preparación y los supuestos que se preguntan; no calcula una nota ni aprueba una adopción.

## Estructura de cada JSON

- `id`: identificador estable, por ejemplo `perro-basico`.
- `version`: entero positivo; incrementar al modificar el contenido de una plantilla.
- `especie`: código del animal al que se dirige el formulario.
- `nombre`, `nivel` (cualquier entero positivo), `dificultad` (nombre libre) y `descripcion`.
- `preguntas`: lista ordenada con `id`, `etiqueta`, `tipo` y `obligatoria`.
- Para `texto`: `max_longitud`. Para `numero`: `minimo` y `maximo`. Para `opcion`: `opciones`, con pares `valor` y `etiqueta`. Se admite `ayuda` opcional.

`catalogo.py` valida los archivos y `CuestionarioForm` construye los campos y sus validaciones a partir del JSON. El identificador de pregunta `version_asignacion` está reservado.

## Añadir una especie y sus formularios

Por ejemplo, para incluir conejos:

1. Añadir `{"id": "conejo", "nombre": "Conejo"}` a la lista `especies` de `apps/protectora/datos/especies.json`. El código debe ser único, empezar por letra minúscula y usar letras minúsculas sin tildes, números o guiones, con un máximo de 20 caracteres. No cambiar los códigos que ya usan animales existentes.
2. Crear la carpeta `apps/idoneo/datos/formularios/conejo/`.
3. Añadir tantos archivos `.json` como se necesiten. Se puede partir de un formulario existente, cambiar su `id` a uno único dentro de la especie, establecer `especie` en `conejo` y adaptar sus preguntas. Cada archivo es completo e independiente; el nombre del archivo no determina el nivel.
4. Definir `nivel` y `dificultad` en cada formulario. Puede haber dos, cinco, seis o más formularios, varios del mismo nivel y niveles superiores a cinco. Se muestran ordenados por nivel e identificador.
5. Ejecutar `python manage.py validar_formularios` para comprobar los JSON y detectar carpetas de especies sin registrar.

La especie aparecerá en las fichas de animales, el administrador, los filtros del buscador y el catálogo de Idóneo. Los formularios de su carpeta estarán disponibles para las solicitudes de animales de esa especie. No hacen falta migraciones nuevas ni reiniciar el servidor para añadir o editar estos JSON; basta recargar la página. Sí hay que desplegar los nuevos archivos si se trabaja en otro servidor.

Una especie puede estar registrada antes de tener formularios: se puede usar en las fichas y búsquedas, y su catálogo muestra que aún no hay formularios disponibles. Al añadirlos pasan a estar disponibles para asignación. Para añadir más formularios a una especie existente basta añadir sus JSON a la carpeta correspondiente.

El campo `Animal.especie` utiliza una función de opciones compartida. `Animal.Especie` conserva las constantes originales para compatibilidad con los datos de ejemplo; su enumeración no determina el catálogo disponible.

## Uso y almacenamiento

1. El miembro entra en Protectora → Solicitudes de adopción → Elegir o cambiar formulario de idoneidad.
2. Solo puede asignar formularios de la especie del animal del expediente y de sus propias protectoras.
3. El solicitante ve el formulario asignado en Adopciones o en Idóneo y envía sus respuestas.
4. Se guardan en campos `JSONField` la definición completa asignada y las respuestas por identificador de pregunta. No hace falta escribir archivos de respuestas en disco.
5. Si se cambia una asignación ya respondida, se exige confirmación y se archivan su definición, respuestas, fechas y asignador en `historial`. Reasignar exactamente la misma definición conserva las respuestas.
6. El informe guarda copias independientes del formulario y de las respuestas. Editar un JSON o reasignar otro nivel no altera los informes existentes. Los cuestionarios anteriores al catálogo siguen siendo consultables y editables con sus cuatro campos originales.

Si la protectora cambia la asignación mientras el solicitante responde, se rechaza el envío del formulario antiguo y se pide recargar la página.

Para preparar la base de datos: `python manage.py migrate`. Para probar el flujo: `python manage.py test apps.idoneo apps.adopciones apps.protectora`.

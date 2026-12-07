# Valverde de la Virgen — INE 24189

Verificación en vivo: 2026-12-07. El adaptador reúne el tablón vigente de la
sede electrónica y el archivo de anuncios mantenido en la web municipal. La
captura pública terminó completa y contiene anuncios urbanísticos y de otras
materias; no se aplican filtros de tema o fecha.

## Fuentes municipales de anuncios

- Tablón oficial Gestiona: <https://aytovalverdedelavirgen.sedelectronica.es/board/>.
  Lectura mediante `municipio.gestiona_board.read_board`, que conserva sesión y
  sigue «Mostrar más» de Wicket. La página ofreció 39 documentos en cuatro
  respuestas (página inicial y 3 peticiones de continuación); `truncated=false`.
  Los 39 tienen fecha de publicación, expediente, procedimiento, categoría y
  descripción publicados por Gestiona. Se conserva el enlace de vista previa y
  UUID de cada documento.
- Tablón web oficial: <https://www.aytovalverdedelavirgen.es/ayuntamiento/tablon-de-anuncios/>.
  Su enlace «Tablón Anuncios Web Municipal» lleva al archivo:
  <https://www.aytovalverdedelavirgen.es/ayuntamiento/tablon-de-anuncios/index1.html>.
  Se recorrieron la página inicial y las páginas `?page=2` a `?page=5` (5 páginas,
  cuatro enlaces «Siguiente»), con 44 anuncios y sus 44 páginas de detalle. Se
  extrajeron fechas explícitas, título, URL de detalle, rótulo de boletín cuando
  existe, descripción y 37 conjuntos de enlaces a documentos/adjuntos oficiales.
  Las fechas están publicadas entre 2015-07-30 y 2025-09-22 en este archivo.
  Incluye anuncios de empleo, ayudas, ordenanzas, patrimonio y urbanismo; por
  ejemplo, «Edicto para la contratación de personal adicional para las piscinas
  de verano 2023» (2023-10-06).

La captura ejecutada con `municipio.anuncios_runner.update` escribió
`evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: 83 anuncios únicos,
39 de Gestiona y 44 del archivo web, 83 identificadores únicos, 83 fechas
explícitas entre 2015-07-30 y 2026-11-26, 7 continuaciones combinadas y
`complete: true`. La deduplicación entre fuentes usa título y fecha; en esta
lectura no se encontraron duplicados entre ambas listas. Las filas conservan
`fuente_origen`, URL de origen y datos originales de Gestiona; todas quedan
`clase: pendiente` para clasificación posterior.

Las listas se recorrieron de principio a fin. Si una página o detalle falla en
futuras lecturas, se conserva lo obtenido y se marca `truncated`; los bucles y
el límite de páginas también marcan truncamiento. No se encontró una página de
archivo municipal separada adicional enlazada desde «Bandos y Anuncios».

## Fuentes que no forman parte del tablón municipal

- BOP de León: <https://bop.dipuleon.es/>. Es un boletín provincial general; no
  se trata como feed municipal independiente. La web y la sede ya enlazan los
  anuncios municipales capturados. El BOP es útil para contrastar publicaciones
  con boletín, por ejemplo, pero no se duplica como una fuente general.
- Perfil de contratación municipal: enlazado desde
  <https://www.aytovalverdedelavirgen.es/>. Es un servicio de contratación
  distinto, no una sección dedicada del tablón, y queda fuera de esta captura.
- La sede municipal también enlaza el portal de transparencia desde
  <https://www.aytovalverdedelavirgen.es/ayuntamiento/tablon-de-anuncios/>;
  no se encontró allí un tercer tablón o archivo de anuncios independiente.

## Planeamiento, proyectos y licencias

La página municipal de tramitación del PGOU
<https://www.aytovalverdedelavirgen.es/ayuntamiento/normativa-municipal/tramitacion-pgou>
describe el proceso y los antecedentes de planeamiento; no ofrece un registro
actualizable de expedientes de proyectos. El portal oficial PLAU de Castilla y
León (<https://servicios.jcyl.es/PlanPublica/default_plau.do>) es un archivo de
instrumentos de planeamiento y requiere navegación JavaScript para consultar
documentos. No se verificó un feed fiable de proyectos urbanísticos con
expedientes municipales individuales, por lo que `proyectos.enabled: false`.
Los anuncios de información urbanística permanecen incluidos en la captura
general de anuncios.

No se verificó un registro público completo de licencias concedidas:
`licencias.enabled: false`. `schedule.enabled: false` y
`geocode.jitter_missing: false`.

## Validación

- Ejecutado con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_valverde_de_la_virgen`: 2 pruebas pasan. Cubren avisos no urbanísticos, fechas ISO, adjuntos, paginación y detección de bucles.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status=ok`, 83 filas, lectura completa, sin clasificar editorialmente.
- Acceso solo de lectura; no se consultaron servicios autenticados ni se escribieron sitios externos.

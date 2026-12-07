# Mansilla de las Mulas — INE 24094

Verificación en vivo: 6 de diciembre de 2026. El adaptador de anuncios usa el
lector Gestiona compartido. La captura obtuvo registros y terminó completa;
no se detectó una lista adicional ni una opción de archivo en el tablón público.

## Tablón oficial y cobertura de anuncios

- Tablón de la [Sede Electrónica municipal](https://ayto-mansilla.sedelectronica.es/board/):
  `https://ayto-mansilla.sedelectronica.es/board/` (Gestiona). La página municipal
  de [Normativa Urbanística](https://www.aytomansilladelasmulas.es/ayuntamiento/urbanismo/)
  enlaza el tablón directamente. La sede expone la lista completa en una página;
  el HTML capturado no contiene el control «Mostrar más» ni otro paginador.
- Captura local con `municipio.anuncios_runner.update`: 1 página inicial, 0
  peticiones de paginación, 8 avisos, `complete: true`, `truncated: false`.
  No se aplicaron filtros por tema, categoría ni fechas.
- Los 8 avisos tienen título, URL oficial de vista previa, fecha de publicación,
  expediente, procedimiento, categoría y descripción. El rango de fechas de
  publicación mostrado por la fuente es 2025-02-10 a 2026-11-30. No se publica
  fecha fin en las filas. Las URL de vista previa oficiales se conservan; las
  páginas de documento muestran formato PDF y un control para descargar copia.
- Categorías originales observadas: «Ayudas y Subvenciones», «Anuncios» y
  «Ordenanzas y reglamentos». Los procedimientos originales incluyen
  subvenciones solicitadas a otra administración, modificaciones de condiciones
  de trabajo, disposiciones normativas, certificados o informes y aprobación o
  modificación de ordenanza fiscal. Las capturas quedan con clase pendiente.
- No se encontró un archivo histórico del tablón en la sede o en las páginas
  municipales consultadas. La sede muestra solo sus avisos expuestos actuales.
  La web municipal indica que los textos auténticos se publican en boletines
  oficiales y tablones municipales, pero no enlaza un boletín municipal propio.
  El BOP general de León y el perfil/plataforma de contratación independiente
  quedan fuera del alcance de este tablero municipal.

## Inventario oficial de planeamiento

La página municipal de [Normativa Urbanística](https://www.aytomansilladelasmulas.es/ayuntamiento/urbanismo/)
enlaza el [Archivo de Planeamiento Urbanístico y Ordenación del Territorio de
Castilla y León (PLAU)](https://servicios.jcyl.es/PlanPublica/default_plau.do)
y su sección de instrumentos en información pública. PLAU describe el archivo
como el registro de instrumentos vigentes municipales y permite consultar y
descargar sus documentos. Se seleccionó la provincia de León (24) y el municipio
Mansilla de las Mulas (selector 094; INE 24094). El inventario consultado está en
`https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&pager.sortname=fPublicacion&pager.sortindex=-3&provincia=24&municipio=094&bIncluirHist=S`.

La lista regional se leyó completa y se activó «Mostrar históricos», que la
propia página ofrece públicamente. Resultado de la ejecución local de
`backfill_proyectos`: 11 documentos de planeamiento, con 31 enlaces oficiales a
ficheros en sus páginas de lista documental. Se conservaron fecha de publicación
y fecha de acuerdo solo cuando figuran explícitamente; el rango de fechas
publicadas es 1997-06-02 a 2024-07-04. Un registro carece de fecha de publicación
en el listado y queda vacío. No hay geometría municipal vinculada a estos
registros; `geometry_status` permanece `unavailable` y no se inventan
coordenadas. La fecha «Actualizado a» del portal no se usa como fecha del acto.

La lectura del archivo visita la página de municipios de León, el listado
municipal y 11 listas de documentos (13 páginas en total). La lista municipal
no presenta paginación. Los ficheros enlazados se guardan como URLs oficiales
`openFichero.do`; no se descargan masivamente los PDF.

## Configuración y límites

- `anuncios.enabled: true` y `anuncios.board_url` apuntan al tablón Gestiona
  oficial. Se usa el lector común `municipio.gestiona_board`; no se sustituye
  por un lector de anuncios personalizado.
- `proyectos.enabled: true` usa el archivo oficial PLAU; no se ha verificado un
  registro público municipal de licencias, por lo que `licencias.enabled: false`.
- `schedule.enabled: false` y `geocode.jitter_missing: false`.
- La captura de anuncios preserva el HTML original de la página y las URL de las
  peticiones en `evidence/gestiona-page-001.html` y `evidence/source-pages.json`;
  `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` son la salida del
  runner local. La extracción del inventario oficial está en
  `evidence/proyectos.jsonl`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_mansilla_de_las_mulas` — 2 pruebas correctas.
Incluyen un aviso no urbanístico y lectura de dos páginas paginadas, además de
fechas e identidad de un documento del inventario PLAU.

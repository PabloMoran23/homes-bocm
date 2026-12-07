# Legazpi — INE 20051

Verificado el 2026-12-07 mediante lectura pública de fuentes oficiales. Captura
local en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Anuncios oficiales

La sede municipal enlaza el tablón desde el sitio oficial. La fuente principal
es el [tablón electrónico de Legazpi](https://legazpi.egoitzaelektronikoa.eus/board).
El listado identifica documento, expediente, procedimiento, categoría,
descripción y fecha de publicación. Los documentos se abren en enlaces oficiales
`/preview-document/<UUID>`.

También se leyó la lista oficial [Ayuntamientos](https://www.legazpi.eus/es/otros-organismos-publicos/ayuntamientos),
que publicó un anuncio con fechas de inicio y fin, área ordenante y PDF. La fila
del calendario de fiestas coincide con el anuncio del tablón electrónico; se
deduplicó conservando las dos fuentes y ambos documentos.

Captura del **2026-12-07**:

- 2 páginas públicas visitadas: tablón electrónico y lista municipal.
- 4 filas de origen deduplicadas a 3 anuncios; `clicks: 1`, `truncated: false`,
  `complete: true`.
- 2 anuncios del tablón publicados el **2026-12-03**: una convocatoria de
  empleo (expediente 53/2026, categoría «Enplegu Publikoa») y un decreto de
  delegación de competencias (2122/2026, categoría «Bestelakoak»).
- Un calendario de fiestas locales: fecha de publicación **2026-09-09** en la
  sede, categoría «Bestelakoak», procedimiento «Erantzukizunpeko Adierazpenak
  edo Komunikazioak», expediente 1149/2026. La lista municipal conserva además
  fecha de inicio **2025-09-04**, fecha final **2026-12-31**, ordenante «Área de
  organización» y el PDF oficial.
- Los expedientes, procedimientos, categorías y descripciones originales se
  conservaron. La fecha del acto civil que aparece dentro del título del decreto
  se dejó como texto, sin usarla como fecha de publicación. Las tres capturas
  quedan `clase: pendiente`.

El tablón no mostró paginación en esta lectura; el lector sigue los enlaces de
página oficiales si aparecen y marca la captura truncada ante bucles, límites o
fallos. La lista municipal tampoco mostró controles de archivo o carga adicional.
No se encontró un archivo histórico público del tablón durante la revisión; por
tanto la captura representa las publicaciones que exponen esas listas ahora, no
un histórico de avisos ya retirados.

La [ordenanza de sede electrónica](https://www.legazpi.eus/files/Ordenantzak/Ordenanza_Sede_Electrnica_Cas_2017_03_15_01.pdf)
define el tablón electrónico municipal como consulta pública sin identificación.
El [Boletín Oficial de Gipuzkoa](https://egoitza.gipuzkoa.eus/gao-bog/castell/bog)
general y el [perfil de contratante](https://www.legazpi.eus/tramiteak/kontratatzaile-profila)
son servicios separados; no se incorporan como fuentes municipales de anuncios.

## Planeamiento / proyectos

Se mantiene la salida normal de proyectos. La página oficial de
[Planeamiento urbanístico](https://www.legazpi.eus/es/planeamiento-urbanistico)
enlaza el [Plan de ordenación urbana](https://www.legazpi.eus/es/planeamiento-urbanistico/plan-ordenacion-urbana),
que indica que se tramita la revisión del PGOU actual y enlaza su micrositio
[Legazpi Plan Orokorra](http://legazpiplanorokorra.eus/). Ese inventario permite
registrar separadamente la revisión del PGOU. La vista revisada no ofrece una
capa geográfica vinculada al expediente, por lo que no se inventan coordenadas
y el registro queda `publication_ready: false`, `geometry_status: unavailable`.
La página de planeamiento presenta algunos grupos de documentos como controles
dinámicos; esta captura de proyectos se limita al proceso vigente de revisión y
no afirma inventariar cada documento descargable del sitio.

No se ha verificado un registro público fiable de licencias concedidas:
`licencias.enabled: false`. `schedule.enabled: false` y
`geocode.jitter_missing: false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_legazpi`
ejecuta 3 pruebas: aviso no urbanístico, fechas/URL, paginación en varias
páginas y detección de enlaces repetidos y páginas fallidas. Captura real mediante
`municipio.anuncios_runner.update`: 3 anuncios, estado completo y ninguna
denegación de acceso.

# Valderrobres — INE 44246

Verificación de fuentes y captura pública: 2026-12-06.

## Tablón municipal

Fuente oficial configurada: https://valderrobres.sedelectronica.es/board/ (HTTP 200,
Gestiona). La portada de la sede, https://valderrobres.sedelectronica.es/info.0,
enlaza el «Tablón de anuncios» directamente con esta lista. Se lee con el lector
compartido `municipio.gestiona_board`; no se aplican filtros de materias, categorías
ni fechas. Los anuncios conservan el identificador de documento y URL oficial de
previsualización, título, expediente, procedimiento, categoría, descripción y fecha
de publicación cuando la sede los muestra.

Captura real mediante `municipio.anuncios_runner.update` con el directorio de salida
local en `evidence/`: 2 filas, 0 clics de paginación, `truncated: false` y estado
`complete: true`. Se visitó una página del tablón y no había botón «Mostrar más».
Ambos avisos observados pertenecen a la categoría original «Ordenanzas y
reglamentos», procedimiento «Aprobación o Modificación de Ordenanza Fiscal
Reguladora», expediente `1750/2026`, fecha de publicación `2026-11-05`:

- «4. Informe tesorería» — descripción sobre el incremento del IPC en ordenanzas
  fiscales. Documento: https://valderrobres.sedelectronica.es/preview-document/1c787e22-5cd6-4766-bade-1b1051625f9f
- «BOPT 5 de noviembre de 2026. - BOP 5 de noviembre» — descripción «anuncio
  modificación tasas municipales incremento IPC 2026». Documento:
  https://valderrobres.sedelectronica.es/preview-document/2b3fd31a-9851-4ae0-9187-a6292c9229df

El detalle del primer documento confirma que la sede ofrece «Descargar una copia»
en la página de previsualización. El registro conserva esa URL pública oficial como
enlace al documento. Las fechas `capturado_at` de los JSONL son tiempos de captura,
no fechas de publicación. Ambos registros están `pendiente` de clasificación.

## Archivos, espejos y límites

Se revisaron los enlaces del tablón y de la portada. No aparece un archivo público
de anuncios anteriores ni otro espejo municipal dedicado. La opción «Archivo» de
la portada abre `https://valderrobres.sedelectronica.es/dossier.1`, catálogo de
trámites filtrado por la solicitud de consulta de fondos del archivo municipal; no
es un archivo del tablón. El mecanismo de búsqueda de la página del tablón busca
anuncios, pero no ofrece un listado histórico independiente. La captura cubre todas
las filas actualmente expuestas por la lista pública; no afirma cobertura histórica.

El sitio `https://www.valderrobres.es/` devolvió HTTP 403 a la consulta pública
directa durante esta revisión. La sede oficial sí fue accesible y es la alternativa
municipal verificable utilizada. La portada de sede también enlaza el perfil del
contratante, pero es un servicio de contratación separado, no el tablón general.
El BOP de Teruel es una gaceta provincial general; no se incorpora como feed, aunque
un aviso municipal concreto aparezca también en ella. No se halló un archivo
provincial dedicado que replique el tablón municipal.

## Planeamiento y otros enlaces útiles

No se verificó un inventario municipal fiable y actualizado de proyectos o
expedientes de planeamiento; por eso `proyectos.enabled` permanece en `false`.
Los documentos estáticos del PGOU y sus modificaciones no son un feed de proyectos
actual. Los anuncios urbanísticos que se publiquen en el tablón sí quedan dentro de
la captura integral de anuncios. El planeamiento oficial está disponible como
[documentación municipal del PGOU y modificación aislada n.º 6](https://www.valderrobres.es/wp-content/uploads/sites/27/2022/12/18-VALDERROBRES_MOD_6_PGOU-REDUCIDO.pdf)
y en la [ficha de geodatos de ICEARAGON](https://icearagon.aragon.es/fichaDescarga/fichaDescarga_44246.html).
Enlaces relacionados, fuera de esta captura: [BOP de Teruel](https://bender.dpteruel.es/DPT/bopt.nsf/)
y [perfil del contratante de la sede](https://valderrobres.sedelectronica.es/contractor-profile-list).

No se inventan fechas de aprobación, coordenadas ni geometrías. Licencias y
calendario están desactivados; `geocode.jitter_missing` es `false`.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_valderrobres` — 3 tests correctos. Incluyen un anuncio no urbanístico con metadatos de origen y paginación simulada del lector compartido.
- Captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; salida real `status: ok`, 2 filas, sin truncamiento.

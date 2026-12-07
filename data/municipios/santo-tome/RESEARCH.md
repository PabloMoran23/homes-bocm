# Santo Tomé — INE 23080

Investigación y captura: 6 de diciembre de 2026.

## Tablón municipal

Fuente oficial configurada: [Tablón de anuncios de la sede electrónica](https://santotome.sedelectronica.es/board/). La sede es una instancia Gestiona (`santotome.sedelectronica.es`); se usa el lector compartido, que conserva categoría y procedimiento originales y no filtra por tema. La portada municipal [santotome.es](https://www.santotome.es/) enlaza su tablón de edictos a la sede. Se consultó también la página oficial del [área de Urbanismo](https://www.santotome.es/ayuntamiento/areas/urbanismo/): no expone otro tablón ni un archivo independiente de anuncios. El BOP de Jaén es un boletín provincial general, no un espejo municipal dedicado, y queda fuera de esta captura. La Plataforma de Contratación es un servicio independiente y también queda fuera.

Captura en vivo mediante `municipio.anuncios_runner.update`, con salida en `evidence/`: **7 anuncios**, **0 clics de paginación**, `complete: true`, sin páginas fallidas. El listado observado no ofreció botón «Mostrar más»; no se detectó archivo público de anuncios retirados en el tablón consultado. El sitio oficial no confirmó que el tablón actual incluya anuncios históricos ya retirados.

Fechas de publicación expresas en los registros: 2026-05-20 a 2026-12-03. Las fechas de fin no estaban disponibles. Los registros incluyen expediente, categoría, procedimiento y descripción cuando aparecen en el listado. Se conservaron identificadores de documento Gestiona y URL pública de vista previa. Ejemplos no urbanísticos incluidos: actas del Pleno y convocatorias de subvenciones; no hay filtro por categoría.

Estado de evidencia: `evidence/anuncios.jsonl` contiene las 7 capturas marcadas `pendiente`; `evidence/anuncios_state.json` registra `complete: true`, `rows: 7` y `clicks: 0`. Todas las URL de documento son de la sede oficial.

## Planeamiento y licencias

La página municipal del área de Urbanismo no publica un inventario de planes, proyectos o expedientes urbanísticos verificable; sus enlaces y contenido comprobados no acreditan un feed de planeamiento. Por ello `proyectos.enabled: false`. No se identificó un registro público de licencias concedidas, así que `licencias.enabled: false`. `schedule.enabled: false` y `geocode.jitter_missing: false`; no se infieren fechas ni coordenadas.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_santo_tome -v`: **2 tests correctos**. Se cubren un aviso de empleo (no urbanismo) y paginación simulada del lector común, incluyendo unión de filas y final de paginación.

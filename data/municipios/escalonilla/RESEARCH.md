# Escalonilla — INE 45062

Verificación y captura en vivo: 2026-12-06.

## Fuentes oficiales y alcance

- Tablón oficial de la sede electrónica: https://escalonilla.sedelectronica.es/board/ . La sede se identifica como la del Ayuntamiento de Escalonilla y el tablón usa Gestiona. Se configura el lector compartido (`anuncios.enabled: true`, `anuncios.board_url` explícita).
- Inicio de la sede: https://escalonilla.sedelectronica.es/ . Muestra anuncios recientes, pero no es un listado independiente ni un archivo completo; se usa el tablón como fuente de captura.
- Portal municipal: https://www.escalonilla.com/ . El sitio presenta una aplicación JavaScript y no se verificó allí otro tablón o réplica oficial completa.

El tablón consultado expuso ocho documentos vigentes en una página; el lector no encontró botón «Mostrar más» ni una página siguiente. No se encontró un archivo histórico del tablón ofrecido desde esta fuente. La sección de navegación «Archivo» de la sede aparece dentro del catálogo de trámites y no se pudo verificar como archivo de anuncios. Por ello, esta captura cubre el listado actualmente expuesto, no publicaciones retiradas históricas. No se observó otro espejo municipal dedicado. La sede enlaza el Boletín Oficial de la Provincia de Toledo, el DOCM y el BOE; son publicaciones generales y no se incorporan como fuentes municipales completas. Tampoco se captura el perfil de contratante como servicio separado.

## Captura

Ejecución de `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status=ok`, 8 avisos, 0 clics de paginación, `truncated=false` y `complete=true`. Los ocho registros tienen fecha de publicación explícita: siete con `2026-11-25` y uno con `2026-11-11`. Todos conservan categoría original `Anuncios`, procedimiento, expediente, descripción y URL oficial `preview-document` cuando están disponibles. No se derivan fechas de documentos ni se descargan/inventan adjuntos.

Incluye avisos de urbanismo y otros asuntos: siete documentos de exposiciones públicas de proyectos (expedientes 257/2026, 300/2026 y 306/2026) y un edicto de acta de notoriedad (381/2026). Los documentos individuales de un mismo expediente se mantienen como avisos distintos porque tienen UUIDs documentales distintos. Los IDs son los IDs globales `gestiona-` estables calculados por el lector compartido a partir del host de sede y el ID del documento. Los registros permanecen `clase: pendiente` para clasificación posterior.

La evidencia de la captura local está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. El estado corresponde a la fecha de captura indicada arriba.

## Otros feeds municipales

No se verificó un feed diferenciado y fiable de proyectos de planeamiento; `proyectos.enabled` queda en `false`. Los anuncios urbanísticos que sí publica el ayuntamiento se incluyen íntegramente en el tablón, sin convertir documentos en proyectos separados. `licencias.enabled` y `schedule.enabled` quedan en `false`; `geocode.jitter_missing` queda en `false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_escalonilla -v`: 2 pruebas correctas. Se comprueba que un aviso no urbanístico se conserva con fecha, y que el lector recorre dos páginas simuladas y mantiene avisos de empleo y calendario fiscal. La captura en vivo con el runner común devolvió ocho registros sin truncamiento.

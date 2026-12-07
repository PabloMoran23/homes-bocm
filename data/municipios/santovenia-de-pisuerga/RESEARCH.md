# Santovenia de Pisuerga: fuentes municipales

## Anuncios oficiales

- Tablón municipal oficial (esPublico Gestiona): <https://santoveniadepisuerga.sedelectronica.es/board/>.
- Página de inicio de la sede, que enlaza y muestra los anuncios más recientes: <https://santoveniadepisuerga.sedelectronica.es/info.0>.
- La captura usa `municipio.gestiona_board.read_board` a través del paso compartido `municipio.anuncios_runner.update`. Se configuraron `anuncios.enabled: true`, la URL oficial del tablón y el adaptador municipal requerido.
- La página del tablón expuso una lista sin botón «Mostrar más» ni enlaces a páginas adicionales. El 2026-12-07 el lector recorrió una página (cero clics de paginación), obtuvo cinco filas y marcó `complete: true`, `truncated: false`. Esto describe la lista que la sede expone actualmente; no se encontró un archivo histórico del tablón enlazado desde la sede. No se consultaron feeds provinciales generales ni servicios de contratación independientes.
- Evidencia local del acceso: `evidence/board.html`, `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Cada fila conserva el ID estable Gestiona, el UUID, su página pública de documento, título, expediente, categoría, procedimiento, descripción y fecha cuando la sede la publica. Las fechas se normalizaron a ISO 8601. La página de inicio y los registros muestran cinco anuncios:

| Fecha de publicación | Título | Categoría | Procedimiento | Expediente |
| --- | --- | --- | --- | --- |
| 2026-12-04 | ANUNCIO RESULTADO BAREMACIÓN PROVISIONAL | Empleo Público | Selecciones de Personal y Provisiones de Puestos | 400/2022 |
| 2026-11-13 | BOCYL 13/11/2026 | Anuncios | Procedimiento Genérico | 745/2026 |
| 2026-11-13 | DECRETO 398/2026 DE 10/11/2026 APROBACIÓN INICIAL | Anuncios | Procedimiento Genérico | 745/2026 |
| 2026-11-13 | Proyecto refundido normalización_2026050 - FIRMADO | Anuncios | Procedimiento Genérico | 745/2026 |
| 2026-11-13 | proyectourbanizacion2026051 - VISADO | Anuncios | Procedimiento Genérico | 745/2026 |

La categoría y el procedimiento originales se conservan sin filtrar por materia. Los cuatro registros del expediente 745/2026 tienen UUID y títulos distintos, por lo que se conservan como publicaciones/documentos distintos. El tablón publica una URL oficial `preview-document` por fila; esa página es la referencia de documento registrada en el JSONL. En la evidencia consultada no se documentaba fecha de fin.

## Planeamiento y proyectos

- Web oficial del Ayuntamiento alojada en la plataforma de municipios de la Diputación: <https://santoveniadepisuerga.ayuntamientosdevalladolid.es/es>.
- Ejemplo de publicación oficial de planeamiento: BOCyL de 2026-06-25 sobre la aprobación definitiva del Plan Especial Industrial: <https://bocyl.jcyl.es/boletines/2026/06/25/pdf/BOCYL-D-25062026-121-20.pdf>. Es una publicación del boletín autonómico, no un tablón municipal ni un archivo dedicado a este municipio.
- El portal municipal y documentos históricos alojados por la Diputación contienen referencias puntuales a instrumentos de planeamiento, actas y acuerdos. No se verificó un inventario municipal actual, una API, un feed ni un archivo oficial sistemático de expedientes de planeamiento que pueda recorrerse como fuente de captura. Por ello `proyectos.enabled: false`; no se fabrican registros a partir de menciones históricas. Si se establece una fuente municipal fiable en una investigación posterior, se puede activar el flujo normal de proyectos.
- No se verificó un registro público municipal de licencias concedidas: `licencias.enabled: false`. `schedule.enabled: false` y `geocode.jitter_missing: false` se mantienen.

## Pruebas y captura

- Pruebas deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_santovenia_de_pisuerga` (4 pruebas, resultado OK).
- Captura en vivo ejecutada con `municipio.anuncios_runner.update` y `manifest._output_dir = evidence/`: `status=ok`, 5 filas, 0 clics, 0 truncadas; todas quedaron con `clase: pendiente`.

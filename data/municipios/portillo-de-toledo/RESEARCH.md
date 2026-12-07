# Portillo de Toledo — INE 45134

Investigación y captura pública: 6 de diciembre de 2026.

## Tablón municipal

Fuente oficial consultada: [tablón de anuncios de la sede electrónica](https://portillodetoledo.sedelectronica.es/board/), alojado en `portillodetoledo.sedelectronica.es` (Gestiona). Se usa el lector compartido `municipio.gestiona_board`; el manifest fija `anuncios.enabled: true` y la URL oficial del tablón. El listado incluye documentos municipales de todas las materias y no aplica filtros.

La captura real mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`, terminó con `status: ok`, 7 avisos, 0 clics de paginación, `truncated: false` y `complete: true`. Se visitó una página del tablón; no había control «Mostrar más» ni una página de archivo o histórico enlazada en el listado visible. El lector conserva los avisos expuestos, su categoría y procedimiento originales, expediente, descripción y enlace de vista previa del documento. Los siete incluyen fecha de publicación documentada; las fechas observadas van de 2026-03-10 a 2026-11-26. No se expuso fecha de fin en las filas capturadas.

| Fecha de publicación | Título | Categoría | Procedimiento | Expediente |
| --- | --- | --- | --- | --- |
| 2026-11-26 | ANUNCIO PADRON SUMINISTRO DE AGUA 3T-2026 | Anuncios | Liquidación | 27/2026 |
| 2026-11-25 | Anuncio de la Lista Definitiva de Admitidos y Excluidos Composición del Tribunal y fecha de exámen | Empleo Público | Selecciones de Personal y Provisiones de Puestos | 41/2026 |
| 2026-11-25 | Anuncio en el Boletín Oficial de la Provincia. Bases TAG. Rectificación errores número de cuenta | Empleo Público | Selecciones de Personal y Provisiones de Puestos | 41/2026 |
| 2026-11-20 | 1741 | Anuncios | Certificados o Informes | 10/2026 |
| 2026-11-19 | A N U N C I O PRECIO PUBLICO SERVICIO AYUDA A DOMICILIO NOVIEMBRE-2026 | Anuncios | Servicios Sociales | 18/2026 |
| 2026-11-18 | Anuncio de la Lista Provisional de Admitidos y Excluidos | Empleo Público | Selecciones de Personal y Provisiones de Puestos | 41/2026 |
| 2026-03-10 | BANDO LIMPIEZA SOLARES 2025 | Anuncios | Procedimiento Genérico | 15/2026 |

Los documentos llevan URL absoluta `https://portillodetoledo.sedelectronica.es/preview-document/<UUID>` en la captura local `evidence/anuncios.jsonl`. Todos quedan con `clase: pendiente` para la clasificación posterior.

## Otras fuentes oficiales y límites

- La página inicial oficial de la sede es [info.0](https://portillodetoledo.sedelectronica.es/info.0); su solicitud directa redirigió repetidamente en bucle durante esta comprobación, por lo que no se usó como otro feed. La fuente del tablón `/board/` sí respondió HTTP 200 y fue leída íntegramente.
- No se encontró un archivo histórico municipal enlazado desde el tablón ni un boletín municipal independiente. La [web municipal](https://www.portillodetoledo.es/) es una página institucional, sin tablón o archivo de anuncios identificable en las páginas verificadas.
- El [Boletín Oficial de la Provincia de Toledo](https://bop.diputoledo.es/webEbop/) ofrece sus propios números y contiene publicaciones de Portillo; es un boletín provincial general, no un espejo o archivo dedicado exclusivamente a este municipio, así que queda fuera de esta captura. La sede municipal ya expone sus avisos pertinentes como documentos propios. No se detectó una réplica municipal adicional alojada por Diputación.
- El tablón vigente solo mostró siete filas y el propio paginador no indicó más páginas. La lectura completa se refiere a ese listado oficial expuesto en la fecha de captura; no demuestra que se ofrezca un histórico de avisos retirados.

## Planeamiento y otros productos

No se verificó un feed municipal actualizado con instrumentos o expedientes de planeamiento; la búsqueda en la sede, la web municipal y fuentes oficiales no encontró inventario mantenido de proyectos. Aunque una publicación del BOP menciona el POM, el BOP provincial no es por sí mismo un feed municipal de proyectos. Por ello `proyectos.enabled: false`. Licencias y agenda se desactivan por falta de fuentes públicas fiables verificadas; `geocode.jitter_missing` permanece en `false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_portillo_de_toledo`: 2 tests correctos. Las pruebas deterministas cubren un aviso ajeno a urbanismo y dos páginas simuladas del lector Gestiona. La evidencia de la captura viva queda en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

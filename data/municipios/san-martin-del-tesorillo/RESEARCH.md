# San Martín del Tesorillo — INE 11903

Investigación y captura pública: 6 de diciembre de 2026.

## Tablón municipal

- Portada municipal: https://www.sanmartindeltesorillo.es/ — HTTP 200; enlace actual «Tablón de Anuncios» dirigido a la sede oficial.
- Tablón oficial Gestiona: https://sanmartindeltesorillo.sedelectronica.es/board/ — HTTP 200.
- Se usa `municipio.gestiona_board.read_board` compartido. Captura en vivo: **9 avisos**, 0 clics de paginación, `truncated: false`, `complete: true`. La tabla cargó sus 9 filas directamente; no mostró paginador «Mostrar más».
- Fechas de publicación expresas: 2026-12-04 (2), 2026-11-30, 2026-11-27, 2026-11-20, 2026-11-10, 2026-11-06, 2026-06-24 y 2024-12-26 (una cada una). El resto de campos de fecha se dejan vacíos si la fuente no los ofrece.
- Categorías originales: Anuncios (4), Empleo Público (3), Presupuesto (2). Los procedimientos, expedientes y descripciones originales se conservan; por ejemplo, aparecen selección de personal, presupuesto, archivo documental, incidencias de circulación y subvenciones. No se aplica filtro temático.
- IDs Gestiona son estables y se derivan de la sede y el UUID documental. Las URLs de detalle son `https://sanmartindeltesorillo.sedelectronica.es/preview-document/<UUID>`.
- El resultado local verificable está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

La antigua ruta del sitio municipal `https://www.sanmartindeltesorillo.es/tablon-de-anuncios` responde 404. No está enlazada desde la portada actual, que enlaza al tablón Gestiona. Se anotó como ruta histórica no disponible, no como una segunda lista vigente. No se identificó un archivo histórico consultable en el tablón actual. El BOP general de Cádiz y los servicios separados de contratación no se incorporan: no son el tablón municipal ni un archivo dedicado de este ayuntamiento. Enlace útil al BOP: https://www.bopcadiz.es/.

## Planeamiento / proyectos

La Diputación de Cádiz mantiene el sitio específico del PBOM municipal: https://www.dipucadiz.es/asistencia-a-municipios/asistencia-tecnica/planeamiento-urbanistico/ayuntamientos/san-martin-del-tesorillo/pbom/ — HTTP 200. La página confirma el PBOM y publica seis documentos oficiales: guía informativa, guía de participación y cuatro hojas cartográficas. Se guarda un único registro para el PBOM con sus seis enlaces, sin inventar fecha de aprobación/publicación, geometría ni coordenadas. Captura local: `evidence/proyectos.jsonl`; `publication_ready: false`, geometría no disponible. El PBOM está en proceso y esta página es el feed documental dedicado verificado, no un registro de acuerdos de aprobación.

Página general de asistencia de la Diputación: https://dipucadiz.es/asistencia-a-municipios/asistencia-tecnica/planeamiento-urbanistico/ayuntamientos/san-martin-del-tesorillo/index.html. Servicio cartográfico informativo de la Junta enlazado desde la página PBOM: https://ws132.juntadeandalucia.es/situadifusion/pages/search.jsf; no se usa como feed de anuncios.

## Validación

- `python -m unittest municipio.test_san_martin_del_tesorillo`: 3 pruebas correctas. Incluye captura de aviso no urbanístico, recorrido de página adicional del lector Gestiona y parsing del registro PBOM sin fechas inventadas.
- Captura en vivo realizada mediante `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`: 9 avisos, estado completo, no bloqueado.
- Captura de proyectos mediante el adaptador: 1 registro, 6 documentos oficiales.
- Sin autenticación, escritura externa, despliegue, base de datos ni geocodificación.

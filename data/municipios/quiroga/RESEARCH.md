# Quiroga: fuentes y captura municipal

## Tablón oficial

- Fuente configurada: [Taboleiro de anuncios da sede electrónica](https://concellodequiroga.sedelectronica.es/board/).
- La web municipal enlaza a esta sede desde su [página de sede electrónica](https://concellodequiroga.com/es/ayuntamiento-de-quiroga/sede-electronica-del-ayuntamiento-de-quiroga/). La sede identifica servicios municipales como contratación, subvenciones y urbanismo.
- La sede es Gestiona (`*.sedelectronica.es`), por lo que `anuncios.enabled: true` y `anuncios.board_url` usan `municipio.gestiona_board.read_board` compartido. Se captura el listado completo visible, sin filtrar por materias, categorías ni fechas. Sus categorías y procedimientos originales se conservan; el pipeline deja los nuevos registros pendientes de clasificación.
- La lectura local en `2026-12-05` fue satisfactoria: 19 anuncios, cero clics de paginación, `truncated: false` y estado `complete: true`. Se visitó una página del tablón. El listado entregó enlaces de previsualización individuales; no se detectó una vista separada de archivo ni un botón de páginas adicionales en la respuesta del tablón. La página pública incluye publicaciones antiguas (2010–2022) junto a las recientes, que se conservan.
- Categorías de origen: `Órganos de goberno` (10), `Anuncios` (5), `Axudas e Subvencións` (3), `Ordenanzas e regulamentos` (1). Procedimientos: `Outros` (12), `Concesión de Subvencións` (3), `Procedemento Xenérico` (2), `Actividades ou Cursos` (1), `Convocatoria de A Xunta de Goberno Local` (1).
- Los 19 registros tienen fecha de publicación documentada: `2010-09-16` (1), `2010-09-27` (1), `2011-01-18` (10), `2021-05-12` (1), `2022-01-24` (1), `2026-06-12` (1), `2026-06-19` (1) y `2026-11-18` (3). La sede proporciona título, expediente, procedimiento, categoría, descripción y URL de previsualización. En esta lectura no expuso fecha de fin ni enlaces de adjuntos separados.
- La evidencia local de la captura solicitada se guardó en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Otras fuentes oficiales y alcance

- La [web oficial de Quiroga](https://concellodequiroga.com/) publica noticias, subvenciones y actuaciones; no se verificó que estas secciones formen un boletín o tablón oficial de anuncios con un archivo íntegro de publicaciones. La sede enlazada es el tablero oficial que se incorpora a la captura.
- La [sede de contratación](https://concellodequiroga.sedelectronica.es/) incluye un perfil del contratante como servicio distinto. No se integra como feed separado. Las publicaciones que también aparezcan en el tablón de anuncios sí entran por la captura general.
- El [Boletín Oficial de la Provincia de Lugo](https://deputacionlugo.gal/es/boletin-oficial-da-provincia-de-lugo/bop) publica anuncios generales de muchas entidades y no es un espejo dedicado exclusivamente al tablón municipal de Quiroga; queda fuera del feed. Se incluye el enlace como referencia. Las convocatorias de Quiroga publicadas en el BOP no se tratan como publicaciones del tablero por defecto.
- No se encontró una página pública separada de archivo del tablón. El listado accesible sí entrega publicaciones de años anteriores. La cobertura se considera completa respecto al listado que expone la sede durante la captura, no respecto de hipotéticos expedientes no publicados allí.

## Planeamiento, licencias y otros pasos

- Se revisaron las páginas oficiales municipales y las secciones de la sede visibles públicamente. No se encontró un registro fiable y estructurado de planeamiento o proyectos urbanísticos con expedientes completos que justifique generar la salida normal de proyectos. Por ello `proyectos.enabled: false`; los avisos municipales de planeamiento que se publiquen en el tablón sí se capturan.
- `licencias.enabled: false`: no se verificó un registro público fiable de licencias concedidas.
- `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Pruebas

Ejecutado con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_quiroga`: 2 pruebas correctas. Cubren un aviso no urbanístico, preservación de categoría/fecha/URL, paginación y deduplicación del lector Gestiona.

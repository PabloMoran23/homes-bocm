# Caniles: fuentes municipales

## Anuncios

- Fuente principal: [tablón oficial de la Sede Electrónica de Caniles](https://caniles.sedelectronica.es/board/), enlazado desde la [web oficial del Ayuntamiento](https://caniles.es/). La sede usa Gestiona; el manifest activa `anuncios.enabled` y fija esa URL, y el adaptador se declara como `municipio.adapters.caniles:CanilesAyuntamientoAdapter`.
- Lector: `municipio.gestiona_board.read_board`, sin filtros de categoría, asunto o fecha. El 7 de diciembre de 2026 la captura visitó la página inicial y realizó un clic “Mostrar más” (2 respuestas/páginas en total); la lectura terminó sin límite ni error (`truncated: false`). Resultado: 27 avisos, guardados como evidencia local en `evidence/anuncios.jsonl`; estado de lectura en `evidence/anuncios_state.json`.
- Categorías originales: Empleo Público (12), Anuncios (11), Presupuesto (2), Ayudas y Subvenciones (1) y Urbanismo (1). Se conservaron también el procedimiento, expediente, descripción y URL de documento que publica cada fila. Las 27 filas muestran fecha de publicación; fechas observadas desde 2018-10-18 hasta 2026-12-04. El registro de 2018 es un modelo de solicitud de obra menor. Un ejemplo ajeno a urbanismo es “Anuncio resultados pruebas psicotécnicas selección Policía Local” (2026-12-04; Empleo Público).
- La sede indica el tablón vigente mediante la tabla Gestiona y su paginador AJAX. No se encontró un archivo histórico o listado municipal adicional ofrecido desde la sede. El lector compartido cubre todo el listado público que expone esta interfaz. La web municipal publica noticias y agenda, no un segundo tablón oficial identificado. El [BOP de Granada](https://bop.dipgra.es/) es un boletín provincial general y queda fuera de esta captura; no se considera un feed municipal omitido. Tampoco se agregó el tablón general de la Diputación ni contratación independiente.
- El certificado TLS de la sede no validó con el almacén CA del entorno de captura. La lectura pudo completarse usando la opción existente del lector para validar la conexión con SSL relajado (`insecure_ssl: true`); se conserva la URL HTTPS oficial. No hubo denegación de acceso.

## Planeamiento y licencias

- No se verificó un inventario o feed municipal fiable de proyectos/planeamiento con registros que puedan capturarse de forma reproducible. Por ello `proyectos.enabled: false`; la web municipal y los avisos Urbanismo de la sede no constituyen un inventario estable del estado de proyectos. No se infieren proyectos ni fechas.
- `licencias.enabled: false`: no se verificó un registro público de licencias concedidas. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Pruebas y captura

- `python -m unittest municipio.test_caniles` (intérprete del lote municipal): 2 pruebas correctas. Cubren metadatos de un aviso de empleo no urbanístico y recorrido de una respuesta paginada con desduplicación.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: 27 filas, 1 clic, `truncated: false`.

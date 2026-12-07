# Daroca — INE 50094

Investigación y captura: 6 de diciembre de 2026.

## Tablón municipal

Fuente oficial principal: [Tablón de anuncios de la sede electrónica](https://daroca.sedelectronica.es/board/). La sede es Gestiona (`daroca.sedelectronica.es`); el manifest activa `anuncios.enabled` y señala esa URL para que `municipio.gestiona_board.read_board` lea el listado sin filtros.

También se revisó la [página municipal de inicio](https://daroca.es/), cuyo enlace de Sede Electrónica conduce a `https://daroca.sedelectronica.es/info.0`. La página de inicio de la sede muestra avisos del mismo tablón. No se encontró un segundo tablón municipal ni una réplica oficial dedicada alojada por la Diputación. El enlace “Consulta Archivo Histórico Municipal” de la sede es un servicio de consulta del archivo documental, no un archivo de avisos publicados. No se incluyó el BOP de Zaragoza general ni la contratación pública independiente: no son espejos dedicados del tablón municipal.

Lectura HTTP pública del listado: una página HTML con 12 filas, sin control “Mostrar más”, paginador ni archivo de anuncios expuestos enlazado. La ejecución real con `municipio.anuncios_runner.update` y `manifest._output_dir = evidence/` devolvió **12 avisos**, `clicks: 0`, `truncated: false`, `complete: true`. Se visitó una página del tablón; el lector usa la paginación Wicket compartida si aparece. El aviso más reciente documenta `2026-12-04` y el más antiguo `2025-05-12`.

Los 12 registros conservaron ID de Gestiona basado en host e identificador UUID, URL pública de vista del documento, título, descripción, expediente, procedimiento, categoría y fecha de publicación donde figuran. Categorías originales: 8 `Anuncios`, 4 `Empleo Público`. Las fechas explícitas se normalizaron a ISO 8601 (`YYYY-MM-DD`); campos ausentes permanecen vacíos. Las URL `preview-document` enlazan al documento publicado; no se añadió fecha de fin ni adjunto separado no expuesto en las filas. El pipeline produjo los 12 con `clase: pendiente`.

Una lectura completa prueba lo que expone el tablón vigente, no un histórico de todos los avisos ya retirados. No se identificó un archivo público de exposiciones anteriores. La página puede cambiar al publicarse o retirarse avisos; un fallo de lectura del siguiente ciclo deberá considerarse parcial.

## Planeamiento y proyectos

La [página municipal de Urbanismo](https://daroca.es/ayuntamiento/areas/urbanismo/) ofrece documentos del PGOU (memorias, normas, planos y planeamiento vigente). Son documentos de planeamiento, pero la página no presenta un inventario fechado de expedientes o una fuente de nuevas publicaciones con paginación/actualizaciones verificables. El [visor/ficha ICEAragón de Daroca](https://icearagon.aragon.es/fichaDescarga/fichaDescarga_50094.html) sirve datos de planeamiento, no un feed municipal de expedientes. Por ello `proyectos.enabled: false`; la captura de anuncios mantiene los avisos urbanísticos si el Ayuntamiento los publica en el tablón. Licencias y calendario también están desactivados; no se inventan fechas ni geometrías y `geocode.jitter_missing` queda desactivado.

## Validación

- `.../venv/bin/python -m unittest municipio.test_daroca -v`: 2 tests correctos. Incluyen un aviso no urbanístico y paginación simulada de dos páginas para el lector compartido.
- Captura en vivo mediante `municipio.anuncios_runner.update`: `status: ok`, 12 filas, cero clics, completa y sin truncar. Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

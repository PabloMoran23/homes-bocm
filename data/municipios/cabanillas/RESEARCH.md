# Cabanillas — INE 31062

Investigación y captura: 6 de diciembre de 2026.

## Tablones y cobertura

Se configuraron las dos listas municipales oficiales observadas:

- [Tablón de anuncios de la sede electrónica Gestiona](https://cabanillas.sedelectronica.es/board/): lectura mediante `municipio.gestiona_board.read_board`, integrada con el lector del adaptador para devolver una unión única. La respuesta pública mostró una página, 10 anuncios y ninguna página adicional («Mostrar más» no estaba presente). Se capturaron 10 avisos con fecha, título, categoría, procedimiento y descripción; categorías de origen: Empleo Público (5), Bandos (2), Anuncios (2) y Ayudas y Subvenciones (1). Fechas: 2026-02-17 a 2026-11-30. Los documentos se enlazan mediante sus URL oficiales `preview-document`.
- [Archivo municipal Tablón de Anuncios](https://www.cabanillas.es/tablon-de-anuncios/): archivo WordPress paginado; se siguieron las cinco páginas públicas (`/`, `/page/2/`, `/page/3/`, `/page/4/` y `/page/5/`) y los 41 detalles enlazados desde ellas. La paginación compacta omite números intermedios según la página; el adaptador sigue los números publicados y rellena la secuencia hasta el último número visible. Fechas explícitas: 2017-11-18 a 2026-02-16. Cada registro conserva título, fecha, categoría WordPress cuando figura, descripción de la entrada, URL del detalle y enlaces documentales publicados. Se encontraron enlaces documentales en 31 de los 41 detalles.

La captura de integración se guardó en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`, asignada a estado pendiente por el pipeline común. Resultado: **51 registros, 51 ID únicos, 51 fechas documentadas, 31 registros con adjuntos; `complete: true`, sin páginas fallidas ni límite alcanzado**. Las 41 publicaciones del archivo y los 10 anuncios de la sede se mantienen como fuentes separadas, con deduplicación por documento y por título/fecha/expediente cuando coincide una publicación reflejada. Los metadatos de expediente, procedimiento y categoría propios de Gestiona se conservan; el archivo web no muestra expediente/procedimiento normalizados.

El detalle de las publicaciones antiguas puede enlazar PDFs y otros documentos oficiales; el colector no descarga esos archivos, conserva sus URL. Los avisos que no presentan adjuntos no reciben enlaces inventados. No se aplicaron filtros por tema ni fecha.

## Planeamiento

La [página municipal de Urbanismo](https://www.cabanillas.es/urbanismo-municipal/) publica documentos identificados de Normas Subsidiarias, proyectos de reparcelación y urbanización, unidades de ejecución y Planes Especiales de Actuación Urbana, además de planos asociados. Se mantiene habilitada la salida normal de proyectos como inventario documental, no como una afirmación de vigencia: `evidence/proyectos.jsonl` contiene 31 enlaces del inventario actual del sitio. No se derivan fechas de aprobación ni coordenadas de la página. El sitio también enlaza las [Normas Subsidiarias en el Sistema de Información Urbanística de Navarra (SIUN)](http://siun.navarra.es/planeamientogeneral.aspx), que es una referencia oficial útil para consultar el planeamiento general.

`licencias.enabled: false`: no se verificó un registro público completo de licencias. `schedule.enabled: false`: la fuente de planeamiento no ofrece un calendario verificable de actuaciones. `geocode.jitter_missing: false`.

## Fuentes fuera de este alcance

El [Boletín Oficial de Navarra](https://bon.navarra.es/) es un boletín general de ámbito foral, no una réplica dedicada al tablón municipal; por eso no se mezcla con la captura. La sede pública ya incluye sus avisos municipales y la web municipal ofrece su propio archivo de tablón. Las publicaciones del BON pueden servir para consultar actos concretos, pero no se reporta el feed general ni otros servicios provinciales como una carencia del tablón municipal.

## Validación

- Pruebas deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cabanillas` — 2 pruebas correctas: aviso no urbanístico con fecha/categoría y recorrido de varias páginas.
- Captura real con `municipio.anuncios_runner.update` y `manifest._output_dir` dirigido a `evidence/`: `status=ok`, 51 filas, 5 avances de archivo tras su página inicial, `truncated=false`.
- Captura real de proyectos mediante el adaptador: 31 registros en `evidence/proyectos.jsonl`.

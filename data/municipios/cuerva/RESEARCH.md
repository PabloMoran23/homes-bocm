# Cuerva (45055): fuentes y cobertura

## Anuncios

Se capturan dos listas oficiales y se devuelve su unión sin filtrar por tema, fecha ni categoría:

1. Tablón vigente de la [Sede Electrónica de Cuerva](https://cuerva.sedelectronica.es/board/), servido por Gestiona. Se usa el lector compartido `municipio.gestiona_board.read_board`, que conserva identificador del documento, expediente, procedimiento, categoría, descripción y fecha cuando la sede los ofrece.
2. Archivo público municipal [Tablón de anuncios](https://cuerva.es/tablon-de-anuncios/). La página expone los enlaces de sus entradas; el adaptador los contrasta con la API pública completa de publicaciones de WordPress (sin parámetro de categoría) para conservar fecha, todas las categorías, descripción y enlaces a adjuntos. Se consultan también los totales y páginas declarados por la API.

La web municipal también presenta noticias y otras entradas fuera de la página dedicada al tablón; no se consideran una lista de anuncios salvo que estén expuestas en ese archivo oficial. La sección de [Obras y Urbanismo](https://cuerva.es/obras-y-urbanismo/) es una página informativa distinta, no otro tablón. El [BOP general de Toledo](https://bop.diputoledo.es/) y los servicios generales de contratación no se incorporan: no son espejos municipales dedicados.

## Captura local verificada

Captura realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` en `evidence/`:

- `https://cuerva.sedelectronica.es/board/`: una página consultada, 1 aviso vigente y 0 clics de paginación.
- `https://cuerva.es/tablon-de-anuncios/`: una página de archivo consultada, con 67 enlaces de avisos.
- `https://cuerva.es/wp-json/wp/v2/categories?per_page=100`: una página de categorías para resolver los nombres originales.
- `https://cuerva.es/wp-json/wp/v2/posts?per_page=100&page=1&orderby=date&order=desc` y `https://cuerva.es/wp-json/wp/v2/posts?per_page=100&page=2&orderby=date&order=desc`: 2 páginas de la API pública sin filtro de categoría; se contrastaron los enlaces con el archivo dedicado. La API devolvió 149 entradas en total y el archivo identificó 67 como avisos.
- Resultado deduplicado: 68 avisos (67 del archivo y 1 de la sede), 68 con fecha de publicación documentada entre 2020-03-03 y 2026-06-02; 68 con categoría, 67 con descripción y 53 con uno o más adjuntos (63 enlaces). Los registros de la sede conservan expediente/procedimiento si se publican; no se infieren datos ausentes.
- `anuncios_state.json` indica `complete: true`, sin páginas fallidas, topes ni ciclos observados. No se hallaron otras listas municipales dedicadas ni espejos oficiales dedicados en la Diputación.

Los documentos y enlaces originales se conservan en `evidence/anuncios.jsonl`; cada registro mantiene su URL oficial y los adjuntos expuestos. El archivo municipal incluye anuncios de empleo, adjudicaciones, ayudas, avisos y otras materias tal como se publicaron. No se aplica clasificación editorial en este adaptador.

## Planeamiento, licencias y programación

Se deja `proyectos.enabled: false`: la sección municipal de urbanismo no ofrece un inventario actual de expedientes de planeamiento; la página de obras muestra noticias sueltas, no un registro fiable. La [Junta de Castilla-La Mancha mantiene un portal de planeamiento municipal](https://urbanismo.castillalamancha.es/planeamiento-municipal-cloned) y ha publicado un [informe sobre la Modificación Puntual n.º 5 de las Normas Subsidiarias de Cuerva](https://urbanismo.castillalamancha.es/sites/default/files/expedientes/cci_toledo_modificacion_puntual_no_5_de_las_nnss_de_cuerva.pdf), que documenta una tramitación concreta, pero no se verificó un inventario municipal completo y vigente que permita una captura fiable de proyectos. El catálogo del [Ministerio de Vivienda y Agenda Urbana](https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/2024_06_27_Castilla-La-Mancha.pdf) registra para Cuerva Normas Subsidiarias de 1997; es una referencia de planeamiento vigente, no un feed de expedientes.

`licencias.enabled: false`: no se encontró un registro público y consultable de licencias concedidas. `schedule.enabled: false`: no se verificó una fuente de ejecución programada. `geocode.jitter_missing: false`.

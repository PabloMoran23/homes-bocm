# Piñor (32061) — fuentes y cobertura

## Tablón municipal

- Fuente principal: [Taboleiro de anuncios de la sede electrónica de Piñor](https://pinor.sedelectronica.gal/board/). La sede identifica el proveedor como esPublico Gestiona; se captura con el lector compartido `municipio.gestiona_board`, que sigue el botón «Máis» y conserva los datos y categorías publicados por el portal.
- La [página de inicio de la sede](https://pinor.sedelectronica.gal/info.0) enlaza el tablón como «Taboleiro de anuncios». El [sitio municipal](https://pinor.es/) también presenta una sección «Tablero de anuncios de Piñor» dentro de «Últimas noticias»; lo observado allí son entradas informativas/editoriales, sin un listado de edictos o documentos oficiales ni archivo de exposición. Se mantiene como enlace útil, pero no se identificó como un segundo tablón oficial de publicaciones administrativas.
- La ficha de Piñor en [FEGAMP](https://www.fegamp.gal/concello/pinor) identifica `https://pinor.sedelectronica.gal` como sede electrónica. No se encontró una réplica oficial del tablón alojada por la diputación ni un archivo público separado del listado Gestiona.
- El [BOP de Ourense](https://bop.depourense.es/) es un boletín provincial general y queda fuera de esta captura municipal. Las publicaciones del Concello que aparecen en el tablón municipal sí se incluyen, como cualquier otra fila, con su categoría original; no se ha incorporado el flujo general del BOP ni plataformas independientes de contratación.

## Captura de evidencia

Lectura realizada en vivo mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` establecido en `evidence/`.

- URL consultada: `https://pinor.sedelectronica.gal/board/`.
- Resultado: 22 avisos, 2 peticiones de «Máis» después de la página inicial (3 páginas/respuestas de listado en total), `truncated=false`, estado completo.
- Categorías originales: Anuncios (12), Axudas e Subvencións (4), Emprego Público (2), Orzamento (1), Bandos (1), Órganos de goberno (1), Ordenanzas e regulamentos (1).
- Procedimientos originales presentes: Subvencións Solicitadas a Outra Administración (7), Concesión de Subvencións (4), Actividades ou Cursos (3), Seleccións de Persoal e Provisións de Postos (2), Disposicións Normativas (2), además de cinco procedimientos de una fila cada uno.
- Las 22 filas tienen fecha de publicación documentada: del 2022-12-30 al 2026-12-04. Ninguna fila muestra fecha final; expediente, categoría, procedimiento y descripción están presentes en las 22. Los enlaces de documento son las páginas oficiales `preview-document` de la sede.
- Los archivos de captura son `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Cada fila queda pendiente de clasificación editorial en el pipeline común.

No se encontró un inventario municipal fiable de proyectos de urbanismo o planeamiento con expedientes publicables y verificables; por ello `proyectos.enabled=false`. Tampoco se verificó un registro público de licencias concedidas (`licencias.enabled=false`). No se activa agenda ni geocodificación y no se sintetizan coordenadas.

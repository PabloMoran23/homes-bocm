# Los Navalmorales (45112)

## Fuentes de anuncios

- Tablón oficial Gestiona: <https://losnavalmorales.sedelectronica.es/board/>. Consultado en directo; el lector compartido Gestiona recorrió la lista completa, con 0 clics de paginación y 2 anuncios vigentes. La sede enlaza los documentos individuales en `preview-document/<uuid>`.
- Tablón municipal legado: <https://www.losnavalmorales.es/index.php?option=com_content&view=article&id=13&Itemid=122>. Página oficial Joomla, actualmente expone 3 anuncios (bolsa de empleo y dos convocatorias de piscina de 2015), con sus bases PDF. La página no documenta fechas de publicación.
- Bandos municipales: <https://www.losnavalmorales.es/index.php?option=com_content&view=article&id=18&Itemid=127>. Página municipal oficial que expone 2 bandos de piscina con sus PDFs. No documenta fechas de publicación. Se captura aunque coincidan en asunto con entradas del tablón legado.

El adaptador devuelve la unión deduplicada de avisos; no aplica filtros de tema, fecha ni categoría. Los dos avisos de piscina aparecen en ambos listados legados con PDFs distintos: cada aviso se registra una sola vez y conserva ambos adjuntos y URLs fuente. El tablón Gestiona es la lista vigente y se lee entero mediante `municipio.gestiona_board.read_board`; el sitio municipal conserva además las páginas legadas expuestas. La captura local en `evidence/anuncios.jsonl` contiene 5 avisos (2 Gestiona y 3 legados, con 5 PDFs), `anuncios_state.json` acredita la lectura completa. Las fechas ISO se conservan solo cuando constan en la fuente: el lector Gestiona comunica las fechas 2026-11-27 y 2026-01-13; las páginas legadas no publican fecha.

## Planeamiento y feeds excluidos

- La página oficial de [Urbanismo](https://www.losnavalmorales.es/index.php?option=com_content&view=article&id=12&Itemid=121) solo muestra el epígrafe “NORMAS SUSIDIARIAS” sin enlace a documentos ni listado de expedientes. No constituye un feed de planeamiento verificable, por lo que `proyectos.enabled=false`.
- La página municipal de [Ordenanzas y Reglamentos](https://www.losnavalmorales.es/index.php?option=com_content&view=article&id=5&Itemid=112) expone documentos normativos estáticos, no un registro de anuncios ni un feed de actuaciones urbanísticas.
- La sede enlaza el [Perfil del contratante](https://losnavalmorales.sedelectronica.es/contractor-profile/), un servicio separado de contratación, excluido del alcance del tablón. El [BOP de Toledo](https://bop.diputoledo.es/) es el boletín provincial general, no un archivo municipal dedicado, y también queda fuera.
- La página municipal de avisos y noticias es un feed de noticias generales, no otro tablón de edictos; no se mezcla con anuncios oficiales.

## Captura y cobertura

Captura en directo de `municipio.anuncios_runner.update` ejecutada con el manifiesto apuntando a `evidence/`: 5 registros, sin páginas fallidas ni límite alcanzado (`complete: true`). Se visitaron las tres páginas fuente: el tablón Gestiona (2 avisos), Tablón municipal legado (3 avisos) y Bandos (2 documentos, duplicados por contenido de los dos avisos de piscina). El sitio Joomla aportó 3 avisos legados únicos y 5 archivos PDF. No se asignaron fechas a los elementos legados porque no están documentadas. La sede Gestiona no mostró más páginas en esta lectura.

El ayuntamiento publica archivos históricos en las dos páginas legadas accesibles, pero no ofrece un índice histórico completo o fechas en ellas; se capturan todos los elementos actualmente expuestos. Los archivos generales del BOP de Toledo y el servicio independiente de contratación no son capturas municipales dedicadas.

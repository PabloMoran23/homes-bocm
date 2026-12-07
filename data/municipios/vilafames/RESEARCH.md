# Vilafamés: fuentes municipales

## Tablón oficial de anuncios

- Fuente capturada: [tablón electrónico de la Seu Electrònica de Vilafamés](https://vilafames.sedelectronica.es/board/), servido por esPublico Gestiona. Se configura `anuncios.enabled: true` y esa URL oficial; el adaptador delega la lectura en `municipio.gestiona_board.read_board`.
- La lista expone anuncios de todas las materias en una tabla común. Se conservan el título, enlace de vista previa del documento, expediente, procedimiento, categoría original, descripción y fecha de publicación si aparecen. No hay filtros por tema, categoría ni fecha. El lector compartido pagina los tablones Gestiona con Wicket cuando la página ofrece «Mostrar más»; no usa `?page=N`.
- Captura de verificación local realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `_output_dir` apuntando a `evidence/`. Visitó una página del tablón (`/board/`), encontró 6 anuncios, hizo 0 clics de paginación y devolvió `truncated: false` (`anuncios_state.json: complete=true`). Rango de publicación explícito: 2026-11-18 a 2026-12-03. Categorías originales: `Anuncis` (2), `Ocupació pública` (2) y `Edictes` (2). Los seis registros incluyen expediente, procedimiento, descripción y enlace de documento; los seis exponen fecha de publicación. Ninguno mostró fecha de fin ni adjuntos separados en la tabla. El pipeline los dejó en `clase: pendiente`.
- El tablón directo no mostró un control de archivo/histórico ni más páginas en esta lectura. No se encontró un espejo oficial municipal separado del mismo tablón. El acceso directo de comprobación a `https://vilafames.sedelectronica.es/info.0` redirigió en bucle durante la lectura; la URL directa `/board/` sí respondió. La página de inicio indexada de la sede enlaza al tablón, sin evidenciar otro archivo.
- El [Boletín Oficial de la Provincia de Castellón](https://bop.dipcas.es/) es el boletín provincial general, no un espejo dedicado del tablón de Vilafamés; se excluye de esta captura. La [web municipal](https://vilafames.org/) y su [archivo de documentos](https://vilafames.org/documents/) publican información institucional, formularios y documentos, pero no se verificó allí otra lista general de anuncios. Se pueden usar como enlaces de consulta complementarios, no como sustitutos del tablón.

## Planeamiento, licencias y otros feeds

- La web municipal contiene una página histórica sobre la [modificación puntual n.º 7 del PGOU](https://vilafames.org/es/modificacio-puntual-pgou/) y documentos municipales que citan el PGOU de 2003. No se encontró un inventario municipal vigente y estructurado de instrumentos/proyectos que permita mantener una salida de proyectos completa y actual. Los conjuntos abiertos de la Generalitat sobre [clasificación](https://dadesobertes.gva.es/dataset/planeamiento-urbanistico-de-la-comunitat-valenciana-clasificacion-urbanistica) y [zonificación](https://dadesobertes.gva.es/dataset/planeamiento-urbanistico-de-la-comunitat-valenciana-zonificacion-urbanistica) son capas de planeamiento territorial, no un registro de expedientes municipales en trámite ni un feed de publicaciones de proyectos. Por ello `proyectos.enabled: false`; la cobertura de publicaciones urbanísticas se limita a las que aparezcan en el tablón general.
- No se verificó un registro público estructurado de licencias concedidas: `licencias.enabled: false`.
- No se configuró calendario de publicaciones (`schedule.enabled: false`). `geocode.jitter_missing` permanece en `false`.

## Pruebas y evidencia

- `python -m unittest municipio.test_vilafames` pasó (2 pruebas): preservación de una convocatoria de empleo y lectura/deduplicación de una segunda página Wicket.
- La captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` preserva la evidencia de la lectura real del tablón.

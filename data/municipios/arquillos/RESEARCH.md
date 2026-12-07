# Arquillos: fuentes municipales

## Anuncios oficiales

Fuente principal: [tablón oficial de la Sede Electrónica de Arquillos](https://arquillos.sedelectronica.es/board/). La [página de trámites del Ayuntamiento](https://arquillos.es/tramites/) identifica el tablón de la sede como el lugar de publicación con validez legal. La portada de la sede, [info.0](https://arquillos.sedelectronica.es/info.0), también muestra avisos, pero es una portada/resumen; no es una lista adicional que deba unirse al tablón.

La sede es Gestiona. Se configuró `anuncios.enabled: true` y la URL oficial `/board/`; usa el lector común `municipio.gestiona_board`, que sigue la llamada Wicket de «Mostrar más» y no filtra por tema, categoría o fecha. Cada aviso conserva su identificador Gestiona estable, URL oficial de vista del documento, título, descripción, expediente, categoría, procedimiento y fecha de publicación si la fuente la muestra. La fecha de fin no aparece en los 14 registros observados. La vista del documento es el enlace de documento expuesto en el tablón.

## Captura comprobada

Ejecución local el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`:

- Feed consultado: `https://arquillos.sedelectronica.es/board/`.
- Páginas: una carga inicial (10 avisos) y una respuesta AJAX de «Mostrar más» (4 avisos); 14 avisos únicos en total. `clicks: 1`, `truncated: false`, `complete: true`.
- Los 14 registros tienen título, fecha de publicación ISO, expediente, categoría, procedimiento, descripción y URL de documento. Fechas publicadas: 2026-01-20, 2026-04-14, 2026-06-12 (2), 2026-10-21, 2026-10-27, 2026-11-10, 2026-11-11, 2026-11-12, 2026-12-01 (3) y 2026-12-04 (2).
- Categorías originales: Anuncios (7), Ayudas y Subvenciones (5), Ordenanzas y reglamentos (1), Presupuesto (1). Se conservaron también procedimientos de subvenciones, elecciones, presupuesto, certificados/informes y acceso a información pública.
- Evidencia local de la captura: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. El estado indica 14 filas y lectura completa. Las clases permanecen `pendiente` para clasificación posterior.

No se encontró paginación histórica ni un archivo de avisos separado en el tablón actual. El enlace a [la sede anterior](https://pst.arquillos.es/opencms/opencms/sede), publicado en la sede actual, redirige a la portada actual; no se pudo consultar como archivo independiente. La web municipal enlaza el [portal de transparencia archivado de Diputación de Jaén](https://admin.dipujaen.es/municipios/Arquillos/portal-transparencia/) para información anterior a 2021, pero es un archivo de transparencia, no un espejo dedicado del tablón. Por ello no se añade como feed de anuncios.

La web municipal indica que su contenido informativo no sustituye lo publicado en sede y boletines. El [BOP general de Jaén](https://bop.dipujaen.es/) puede publicar actos de Arquillos, pero no es un tablón municipal ni un archivo dedicado a este Ayuntamiento; queda fuera del alcance de esta captura. El perfil de contratante también es un servicio separado, no una lista del tablón municipal.

## Planeamiento y otros feeds

No se verificó un feed público fiable de planeamiento o proyectos urbanísticos. El catálogo de la sede contiene trámites de urbanismo, pero no un inventario de planes, publicaciones o expedientes de planeamiento. La web municipal no ofrece un feed urbanístico consultable; las rutas genéricas de urbanismo probadas devolvieron 404. Por eso `proyectos.enabled: false`. `licencias.enabled: false` porque tampoco se verificó un registro público fiable de licencias concedidas. No se inventan coordenadas ni geometrías. La programación está deshabilitada y `geocode.jitter_missing` permanece en `false`.

## Prueba

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_arquillos` ejecuta la prueba determinista de paginación, que incluye avisos no urbanísticos y comprueba la conservación de categoría y fecha.

# Hervás: fuentes municipales

## Tablón de anuncios

- Fuente oficial: [Tablón de anuncios de la sede electrónica de Hervás](https://hervas.sedelectronica.es/board/).
- Sede oficial: [hervas.sedelectronica.es](https://hervas.sedelectronica.es/).
- La sede está alojada en Gestiona (`hervas.sedelectronica.es`). El manifest habilita `anuncios.enabled: true` y fija el tablón oficial; la captura usa el lector compartido `municipio.gestiona_board.read_board` sin filtros de categoría, asunto ni fecha.
- El tablón carga registros con «Más publicaciones» mediante seis respuestas AJAX tras la página inicial. La lectura en vivo del 2026-12-07 recorrió 7 respuestas/páginas (1 inicial + 6 cargas), capturó 127 anuncios, y el lector informó `truncated: false`. Las cargas AJAX usan una URL de sesión de la propia sede; las siete respuestas HTML y sus URLs se preservan en `evidence/source_pages/` y `evidence/visited_pages.json`.
- Fechas explícitas de publicación: 127/127, desde `2011-12-15` hasta `2026-11-26`. Categorías originales: Órganos de gobierno (56), Ordenanzas y reglamentos (42), Anuncios (21), Empleo Público (7) y Urbanismo (1). Procedimiento, expediente y descripción están presentes en los 127 registros. No se encontró fecha de fin en las filas. Los registros mantienen el enlace oficial `preview-document` como `url`; cada detalle puede ofrecer su documento PDF.
- Resultado de `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status=ok`, 127 filas, 6 clics, 127 `pendiente`, `complete=true`. Los JSONL y el estado de captura se guardan en esa carpeta.
- Revisadas la portada, el tablón y las opciones de navegación de la sede: no se encontró un segundo archivo oficial municipal ni un espejo dedicado en la Diputación. La página del [Boletín Oficial de la Provincia de Cáceres](https://bop.dip-caceres.es/) es una publicación provincial general, no un tablón municipal dedicado; queda fuera de esta captura. El sitio también enlaza el perfil de contratante como servicio separado, fuera del tablón.

## Planeamiento y licencias

- Los anuncios publicados en el tablón que tratan de urbanismo, incluidos los de planeamiento, ya forman parte de la captura general de anuncios.
- No se verificó un inventario municipal independiente y fiable de proyectos o planeamiento. Por eso `proyectos.enabled: false`; esta decisión no filtra ni excluye avisos del tablón.
- No se verificó un registro público de licencias concedidas (`licencias.enabled: false`). `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Validación

- `python -m unittest municipio.test_hervas`: 1 test aprobado. La prueba usa páginas Gestiona simuladas deterministas, verifica dos páginas y comprueba la conservación de un anuncio de empleo no urbanístico, categoría, fecha e ID.
- Captura en vivo: ejecutada mediante `municipio.anuncios_runner.update` contra el tablón oficial con salida dirigida a `evidence/`; sin páginas fallidas ni límite alcanzado.

# El Toboso: fuentes y cobertura

## Tablón municipal

- Fuente oficial: [Tablón de anuncios de la sede electrónica](https://eltoboso.sedelectronica.es/board/), servido por Gestiona. Se configura `anuncios.enabled: true` y el runner usa `municipio.gestiona_board`, que sigue el control AJAX «Más publicaciones» sin filtrar por asunto, categoría o fecha.
- La portada de la sede ([inicio](https://eltoboso.sedelectronica.es/info.0)) muestra un resumen de anuncios y enlaza al tablón completo. El endpoint de `/board/` expone las filas vigentes accesibles con paginación. En la navegación observada no apareció un archivo separado de anuncios históricos; se capturaron todas las filas que el tablón ofreció.
- Captura en `evidence/` mediante `municipio.anuncios_runner.update`: estado `ok`, 21 registros, 1 continuación AJAX, `truncated: false`, `complete: true`. Se visitaron dos respuestas: `https://eltoboso.sedelectronica.es/board/` y la URL de continuación Wicket solicitada por el control «Más publicaciones»; ambas respuestas originales están preservadas como `source-page-01.html` y `source-page-02.html`. `anuncios.jsonl` y `anuncios_state.json` son la salida exacta del runner.
- Los 21 registros incluyen ID Gestiona estable y único, título, URL oficial de previsualización, expediente, procedimiento, categoría, descripción y fecha de publicación. La fecha de fin no está disponible en estas filas. Fechas publicadas: 2016-01-29 (4 registros), 2025-12-05 (1), 2026-03-05 (1), 2026-04-14 (1), 2026-05-06 (1), 2026-06-15 (1), 2026-07-13 (6), 2026-09-24 (3), 2026-09-25 (2) y 2026-10-30 (1).
- Categorías originales: Empleo Público (10), Presupuesto (4), Órganos de gobierno (4), Ordenanzas y reglamentos (2) y Anuncios (1). Se conserva todo el tablón, también avisos ajenos a urbanismo, como actas y empleo público. Los registros capturados quedan `clase: pendiente` para clasificación posterior.
- El tablero del [Boletín Oficial de la Provincia de Toledo](https://bop.diputoledo.es/webEbop/) contiene publicaciones provinciales, pero no es un espejo dedicado al tablón municipal y no se incorpora a esta captura. La sede también enlaza perfiles de contratante para Alcaldía y Pleno; son servicios de contratación separados, no tablones ni archivos municipales dedicados, y quedan fuera de esta captura. Son referencias útiles para sus ámbitos propios.

## Planeamiento, licencias y otros servicios

- Revisadas la [web municipal](https://eltoboso.es/) y las secciones públicas de la sede. No se encontró un inventario municipal fiable y separado de instrumentos/proyectos de planeamiento ni un registro público de licencias concedidas. Por eso `proyectos.enabled: false` y `licencias.enabled: false`; los anuncios urbanísticos que aparezcan en el tablón sí se capturan sin exclusión.
- `schedule.enabled: false` y `geocode.jitter_missing: false`. No se añade ni se infiere geometría o fecha.

## Verificación reproducible

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_el_toboso` pasa (2 pruebas): preservación de categoría/procedimiento/fecha de un anuncio no urbanístico y recorrido deduplicado de paginación.

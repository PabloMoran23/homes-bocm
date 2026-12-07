# Munera: fuentes municipales

## Tablón de anuncios

Fuente oficial principal: [Tablón de anuncios electrónico del Ayuntamiento de Munera](https://munera.sedipualba.es/tablondeanuncios/), alojado en la sede provincial Sedipualba. El ayuntamiento enlaza esta sede desde su [web municipal](https://munera.es/) y su portada de sede muestra los anuncios más recientes como acceso al mismo tablón. Revisé también la [página municipal de sede electrónica](https://munera.es/sede-electronica/); no expone otro listado autónomo ni un archivo diferente. El [perfil del contratante](https://www.munera.es/homepage/perfil-del-contratante) es un servicio contractual independiente, no un espejo del tablón; el BOP de Albacete general también queda fuera del alcance.

El tablón devuelve un selector ASP.NET público de dos páginas. En la captura se visitó la lista inicial (30 registros), se envió el selector de página con el estado ASP.NET devuelto por la sede (28 registros adicionales) y se visitaron los 58 detalles oficiales para recoger sus enlaces de documentos. Identificadores deduplicados: 58. Total de adjuntos oficiales recogidos: 124. Estado del runner: `complete=true`, `truncated=false`, `clicks=1`. No hubo páginas fallidas ni anuncios sin título o fecha de publicación en esta captura. La fecha más antigua documentada por la sede es 2017-09-08; la más reciente es 2026-11-25. Se conservaron también fechas finales de exposición, cuando se muestran. Las listas no exponen categorías, procedimiento o descripción estructurados; los títulos y las fechas proceden de las filas, y documentos/expedientes de los detalles cuando aparecen.

Ejemplos de cobertura temática (sin filtro): empleo público, bandos, ordenanzas y reglamentos, subvenciones, hacienda, medio ambiente y avisos. Los documentos adjuntos se enlazan desde cada registro, sin copiar ni transformar el original.

La captura reproducible local se ejecutó mediante `municipio.anuncios_runner.update` con `manifest._output_dir` establecido en `evidence/`. Resultados preservados en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Planeamiento y otros feeds

No se verificó un inventario municipal fiable de expedientes de planeamiento: la web municipal ofrece información y noticias, pero no un registro oficial estructurado de instrumentos/expedientes. Por eso `proyectos.enabled: false`; los anuncios urbanísticos que sí se publiquen en el tablón se conservan dentro de la captura general. Licencias y calendario permanecen desactivados y no se asigna jitter a coordenadas ausentes.

La sede contiene un enlace al perfil de contratante para información contractual. No se usa como feed de anuncios: es un servicio distinto y la captura solicitada incluye el tablón municipal y sus espejos oficiales dedicados. No se detectó una réplica del tablón alojada por la Diputación aparte de la propia sede Sedipualba.

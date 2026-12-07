# Godella — INE 46135

Verificación de fuentes y captura: 7 de diciembre de 2026. La captura en vivo
usa lectura pública de solo lectura y guarda evidencia local en
`evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Tablón oficial y cobertura

- Tablón actual: https://sede.godella.es/tablondeanuncios/default.aspx
- Registro/detalle de anuncios, p. ej.:
  https://sede.godella.es/tablondeanuncios/anuncio.aspx?id=85584
- RSS oficial: https://sede.godella.es/tablondeanuncios/tablon_rss.aspx
- Archivo municipal anterior:
  https://www.godella.es/es/transparencia/tablon-edictos
- El propio ayuntamiento indica que los anuncios actuales se publican en la sede:
  https://www.godella.es/es/pagina/anuncios-del-departamento

El portal es Sedipualb@, no Gestiona. Se consultó la página completa del tablón,
su selector de páginas y la fuente RSS. La página anunció 15 páginas con 30 filas
cada una (450 avisos expuestos). La captura leyó la primera página (30 avisos),
intentó avanzar mediante el postback oficial ASP.NET, pero el servidor devolvió de
nuevo la página 1. El RSS añadió cero registros únicos: sus 20 elementos más
recientes ya estaban en esa primera página. Por tanto el lector conserva los 30
avisos obtenidos y escribe `complete: false` / `truncated: true`; los otros
14 bloques del selector siguen sin cobertura y no se presenta la captura como
completa.

Se visitaron la página inicial, una solicitud de paginación que repitió la primera
página, el RSS, el enlace al archivo municipal y las 30 páginas de detalle de los
avisos capturados. El archivo municipal histórico no respondió dentro del timeout
de lectura de 8 segundos. La versión pública indexada presenta listados históricos
por años (2020, 2019, 2018 y anteriores); la sede actual enlaza allí para avisos
más antiguos. La consulta del archivo fallida y la falta de avance de página quedan
registradas como brechas de cobertura, no como listas vacías. No se sortearon
restricciones ni se intentó iniciar sesión.

Todos los 30 registros de la página leída tienen fecha de exposición y fin
explícitas, normalizadas a ISO. Los detalles aportaron 57 enlaces de documentos
adjuntos (30 avisos), título y texto descriptivo en 29. El portal no muestra una
categoría o procedimiento asociado a cada fila/detalle consultado. El original,
incluido empleo, convocatorias de órganos, convenios, normas, subvenciones y
urbanismo, se conserva sin filtrar; la captura queda `pendiente` de clasificación.
No se consultó el BOP provincial general ni el servicio de contratación general,
que son feeds distintos, no el tablón municipal.

## Planeamiento y proyectos

- Página oficial del PGOU vigente y sus modificaciones:
  https://www.godella.es/es/content/pgou
- Página de presentación del PGOU:
  https://www.godella.es/es/pagina/plan-general-ordenacion-urbana
- Inventario de anuncios departamentales, que ahora remite al tablón actual:
  https://www.godella.es/es/pagina/anuncios-del-departamento

El inventario municipal del PGOU enumera el plan general vigente, sus
modificaciones y el Plan de Reforma Interior del Sector 11. Se conserva como
salida normal de proyectos desde la página inventariada. Sus enlaces y títulos son
oficiales; no se asignan fechas salvo las que aparecen como parte del título, y no
se inventan coordenadas. El portal no publica geometría enlazada a esos
instrumentos, así que los proyectos salen con `publication_ready: false` y
geometría no disponible. El contenido "PGOU en trámite" revisado se identifica
como versión anterior/ocultada y no se usa como planeamiento actual. No se ha
verificado un registro público de licencias concedidas.

## Validación

- `python -m unittest municipio.test_godella`: 3 pruebas correctas. Cubren fechas
  y título de un aviso de empleo público, parser RSS y recorrido de una segunda
  página simulada con deduplicación y adjuntos.
- `municipio.anuncios_runner.update` con `_output_dir` apuntando a `evidence/`:
  `status=ok`, 30 avisos, 1 intento de postback, `truncated=true`.
- `licencias.enabled: false`, `schedule.enabled: false` y
  `geocode.jitter_missing: false`.

# Higuera la Real — 06067

## Fuentes oficiales de anuncios

- [Tablón de anuncios de la sede electrónica](https://higueralareal.sedelectronica.es/board/) — sede oficial Gestiona. Lectura anónima HTTP 200. Se recorrió la página inicial y la página AJAX «Mostrar más»; 23 avisos, lectura completa. Se conservan la URL de documento, título, descripción, expediente, procedimiento, categoría y fecha de publicación tal como los expone el tablón.
- [Tablón de anuncios municipal](https://higueralareal.es/tablon.php?ini=0) — archivo oficial del Ayuntamiento, servido por la [Diputación de Badajoz](https://www.dip-badajoz.es/). Se siguieron los enlaces numerados y el enlace de última página; se visitaron 27 URL de listados (incluidos offsets vacíos que marcan el fin) y 181 páginas individuales. El archivo devolvió 181 anuncios únicos. Título, fecha ISO explícita en el listado, texto de la página y recursos enlazados se guardan cuando están presentes.
- La unión deduplicada de ambas fuentes produjo **204 avisos** (181 del archivo web y 23 de Gestiona; sin coincidencias exactas de título y fecha). Todas las filas tienen fecha publicada explícita y descripción extraída; 178 exponen al menos un enlace de recurso/imagen. En los avisos Gestiona se conservaron las categorías originales: «Ordenanzas y reglamentos» (18), «Presupuesto» (3) y «Anuncios» (2); se conserva también el procedimiento «Procedimiento Genérico» y otros valores cuando aparecen. Las fechas cubren 2013-04-29 a 2026-11-17. IDs son deterministas e incluyen identidad documental; nuevas capturas quedan como `pendiente`.

La captura en vivo del 2026-12-06 terminó con `truncated: false`, 204 filas y `complete: true`. `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` son la evidencia de esa lectura. El parser termina cada rama al encontrar un listado sin anuncios: el sitio deja enlaces «Siguientes» hacia offsets vacíos después del último resultado. Se siguen por separado los demás enlaces numerados para no abandonar páginas válidas.

## Planeamiento y cobertura

- [Registro de Instrumentos de Planeamiento de SITEX](https://sitex.juntaex.es/SITEX/ptofiguras/ripu) — registro oficial de la Junta de Extremadura. La respuesta pública incluye filas de Higuera la Real y enlaces a sus fichas. Se extrajeron 12 instrumentos municipales con expediente, código de tipo, estado, fecha de registro e hipervínculo individual; fechas de registro no se presentan como aprobación o publicación. La captura está en `evidence/proyectos.jsonl`.
- La geometría no se expone en este inventario y no se infiere. Los registros mantienen `lat`, `lon` y `geometry` vacíos y `publication_ready: false`. Se conserva la salida de proyectos normal de SITEX, separada del tablón de anuncios.
- [DOE de Extremadura](https://doe.juntaex.es/) publica acuerdos y anuncios urbanísticos, pero es un boletín general, no un espejo municipal exhaustivo. El [BOP de Badajoz](https://www.dip-badajoz.es/) y el [Perfil del Contratante / Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/) son feeds generales o servicios de contratación separados y quedan fuera de esta captura; no se considera incompleto el tablón municipal por su omisión.
- No se verificó un registro público de licencias concedidas. `licencias.enabled`, `schedule.enabled` y `geocode.jitter_missing` quedan en `false`.

## Validación

- `python -m unittest municipio.test_higuera_la_real` — 3 tests aprobados, incluido un aviso de empleo no urbanístico y recorrido de dos páginas.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` fijado a `evidence/`: 204 filas, lectura completa.
- Captura SITEX mediante el adaptador: 12 filas municipales, sin coordenadas fabricadas.

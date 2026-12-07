# Magallón — fuentes y captura

## Anuncios oficiales

- Fuente principal: [Tablón de anuncios de la sede electrónica](https://magallon.sedelectronica.es/board/), plataforma Gestiona. Se usa el lector común `municipio.gestiona_board`; el manifest activa `anuncios.enabled` y fija la URL oficial.
- Página visitada el 2026-12-06: una página HTML, HTTP 200, 32,190 bytes; sin control «Mostrar más» ni indicador de páginas adicionales (`clicks=0`). La respuesta incluye el buscador del tablón, pero no ofrece un índice/archive separado. El acceso a `https://magallon.sedelectronica.es/info.0` redirigió en bucle; el tablón `/board/` sí es accesible y la ficha oficial indexada confirma que existe.
- Captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: 3 anuncios, 3 IDs Gestiona estables, `complete=true`, sin anuncios duplicados. Se conservaron los títulos, URL de documento, expediente, procedimiento, categoría, descripción y fecha explícita; la fuente no expuso fecha de fin ni enlaces adjuntos distintos de la vista del documento.
- Metadatos de publicación leídos: 2026-12-03, «ANUNCIO FORMACIÓN CENSO EXTRANJEROS RESIDENTES» (expediente 522/2026; Elecciones; Anuncios); 2026-12-01, «Edicto BOPZ Padrón Fiscal - Noviembre 2026» (743/2026; Autoliquidación; Anuncios); 2026-12-01, «Edicto BOPZ Padrón Fiscal - Zumba y Baile moderno Noviembre 2026» (742/2026; Autoliquidación; Anuncios). La captura incluye el aviso de Elecciones, un tema no urbanístico.
- La página municipal de noticias y el perfil del contratante no son tablones/archivos municipales dedicados de anuncios; no se incorporan como fuentes de anuncios. El BOPZ general y la contratación independiente quedan fuera del capture municipal. Los documentos del BOPZ reflejados en la sede son avisos del propio tablón y sí se incluyen.
- La página [oficial de Urbanismo](https://magallon.es/areas/urbanismo/) y el apartado de transparencia de [planeamiento y normativa urbanística](https://magallon.es/ayuntamiento/portal-de-transparencia/planeamiento-y-normativas-urbanisticas/) son inventarios documentales de planeamiento, no otro tablón de avisos; se registran como feed normal de proyectos.

## Planeamiento / proyectos

- Feed oficial verificado: [Urbanismo municipal](https://magallon.es/areas/urbanismo/). Expone documentos del Plan General de Ordenación Urbana y del Plan Parcial «Polígono Montecillo».
- El adaptador agrupa los cinco PDFs del PGOU en un registro y los dos PDFs del Plan Parcial en otro, con URLs documentales originales. Fechas de publicación/aprobación, geometría y coordenadas no aparecen en el índice y se dejan vacías. Los formularios de solicitud de licencias de la misma página no se capturan como proyectos.
- `proyectos.enabled=true`; `licencias.enabled=false`, porque la fuente ofrece formularios, no un registro público de licencias concedidas. `schedule.enabled=false` y `geocode.jitter_missing=false`.

## Pruebas y ejecución local

- Pruebas deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_magallon` — 3 pruebas correctas; cubren un aviso de empleo (no urbanismo), paginación en más de una página y el inventario de planeamiento.
- Captura local: `municipio.anuncios_runner.update` con `manifest._output_dir` en `evidence/`; resultado `status=ok`, `rows=3`, `clicks=0`, `truncated=false`.
- Evidencia HTML conservada en `evidence/magallon-board.html`.

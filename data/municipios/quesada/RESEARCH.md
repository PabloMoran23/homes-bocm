# Quesada (23073), Jaén

## Fuentes y alcance

- Tablón oficial municipal: <https://quesada.sedelectronica.es/board/>. La sede identifica este enlace como “Tablón de anuncios”; la web del Ayuntamiento también lo enlaza directamente desde su página de Transparencia (<https://ayuntamientoquesada.es/transparencia/>).
- Plataforma: Gestiona de esPublico. Se configura `anuncios.enabled: true` y se usa el lector compartido `municipio.gestiona_board`; el adaptador municipal declarado en el manifest es `municipio.adapters.quesada:QuesadaAyuntamientoAdapter`.
- La lectura captura sin filtrar por materia las filas del tablón. No se encontró una interfaz de archivo histórico separada; la página expone el listado vigente y su paginación “Mostrar más”. En esta lectura aparecen anuncios desde 2023, pero eso no demuestra que incluya todos los anuncios históricos ya retirados.
- La web municipal enlaza el BOP de Jaén (<https://bop.dipujaen.es/>). Es el boletín provincial general, por lo que queda fuera de esta captura. No se reporta como hueco del tablón municipal. El perfil del contratante/contratación independiente también se mantiene fuera de alcance.
- La sección municipal de transparencia (<https://ayuntamientoquesada.es/transparencia/>) ofrece un portal de transparencia y el BOP, pero no se verificó allí otro tablón municipal ni un listado público de anuncios que amplíe el board.

## Captura verificada

- Captura en vivo realizada con `municipio.anuncios_runner.update` el 2026-12-07; resultado `status: ok`.
- URL consultada: <https://quesada.sedelectronica.es/board/>.
- Páginas: 4 respuestas de listado (página inicial y 3 llamadas “Mostrar más”); `clicks: 3`, `truncated: false`, `complete: true`.
- Registros: 37, unión deduplicada por los IDs estables del lector Gestiona. Todos conservan enlace de previsualización, título, fecha de publicación, expediente, procedimiento, categoría y descripción; no se observó un campo de adjunto en las filas leídas.
- Las 37 filas tienen fecha explícita, entre 2023-07-05 y 2026-12-04. Categorías originales: Anuncios (16), Ayudas y Subvenciones (8), Ordenanzas y reglamentos (5), Órganos de gobierno (4), Empleo Público (2) y Presupuesto (2). Los registros quedan con clase `pendiente` para clasificación posterior.
- Evidencia local del resultado y estado: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Planeamiento y otros feeds

No se encontró un feed municipal fiable y consultable de planeamiento (listado vigente de instrumentos/proyectos, con documentos asociados) en la web municipal, el portal de transparencia o el tablón. Por eso `proyectos.enabled: false`; no se generan proyectos a partir de anuncios generales ni del BOP. `licencias.enabled: false`, `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_quesada` pasa. Las pruebas incluyen un aviso no urbanístico y paginación con cap para verificar que se devuelvan las páginas leídas marcando el resultado truncado.

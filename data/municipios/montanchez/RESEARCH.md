# Montánchez — INE 10126

## Cobertura de anuncios

Fuente oficial comprobada el 2026-12-06: [sede electrónica municipal](https://montanchez.sedelectronica.es/info.0), cuyo menú enlaza al [Tablón de anuncios](https://montanchez.sedelectronica.es/board/). La sede identifica esPublico Gestiona y el tablón usa la carga Wicket «Mostrar más». Se utiliza el lector Gestiona compartido, sin filtros por materia, categoría o fecha.

La lectura en vivo recorrió **2 páginas** (página inicial y 1 petición «Mostrar más»), capturó **15 avisos**, y terminó sin truncamiento (`complete: true`, `truncated: false`). La lista pública presenta anuncios actualmente expuestos; no hay enlace ni control de archivo/histórico en la página revisada. No se encontró una segunda lista o espejo municipal de avisos en la sede. La consulta no está limitada por categorías: aparecen ordenanzas, presupuesto, ayudas/subvenciones, bandos, anuncios y empleo público. Los registros conservan los IDs Gestiona estables, URL pública de vista previa, título, descripción, expediente, procedimiento, categoría y fecha de publicación si la fuente la muestra. No se inventan fecha de fin ni adjuntos directos que el índice no proporciona; el enlace de vista previa oficial queda en `url`.

Fechas de publicación observadas: **2026-01-19 a 2026-12-04**; 14 de 15 avisos incluyen fecha explícita. Los metadatos de categoría y procedimiento se conservaron tal como aparecen en el tablón. El detalle por aviso y el estado de captura están en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

El Boletín Oficial de la Provincia de Cáceres y el Diario Oficial de Extremadura son boletines generales y no un archivo dedicado del tablón municipal. No se incluyen como feeds del tablón. Son fuentes útiles para publicaciones oficiales relacionadas: [BOP Cáceres](https://bop.dip-caceres.es/) y [DOE](https://doe.juntaex.es/). Por ejemplo, el DOE publica anuncios urbanísticos del Ayuntamiento; esa publicación general no se trata como una lista municipal de proyectos.

## Planeamiento y proyectos

El DOE confirma que Montánchez tiene Plan General Municipal aprobado definitivamente en 2009, publicado en 2010, y que ha habido modificaciones. Se localizó el [anuncio DOE de 2026 sobre la modificación puntual n.º 7](https://doe.juntaex.es/otrosFormatos/html.php?anio=2026&doe=470o&xml=2026080340). No se verificó un inventario municipal fiable y consultable de proyectos urbanísticos, ni un feed continuo de planeamiento separado del tablón. Por ello `proyectos.enabled: false`; la captura de anuncios sigue recogiendo todos los avisos del tablón, incluidos los que sean urbanísticos. `licencias.enabled: false` porque no se encontró un registro público verificable de licencias concedidas. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Validación

- `python -m unittest municipio.test_montanchez -v` con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`: 2 pruebas correctas. Cubren un aviso no urbanístico con categoría/procedimiento/fecha y paginación entre dos páginas.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` establecido en `evidence/`: `status: ok`, 15 avisos, 1 clic, 0 truncamiento.
- No se accedió a áreas autenticadas ni se escribió en sitios externos.

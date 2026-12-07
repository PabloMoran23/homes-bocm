# Carrión de los Céspedes: fuentes y cobertura

## Tablón municipal

- Fuente capturada: [Tablón Electrónico de Edictos del Ayuntamiento](https://sede.carriondeloscespedes.es/tablon-1.0/do/entradaPublica?ine=41025).
- Página de origen comprobada: [Sede Electrónica municipal](https://sede.carriondeloscespedes.es/). El portal municipal enlaza a su sede electrónica.
- El tablón expone un listado de edictos del municipio INE 41025, con campos de referencia, asunto, órgano/origen, fecha de publicación, caducidad y enlace de descarga; el archivo enlazado sirve el PDF del edicto. Se conservaron también el enlace permanente y el estado de diligencia donde están disponibles.
- Se recorrió una página del listado, con cinco avisos: referencias 297, 294, 289, 217 y 108. La captura del 2026-12-06 devolvió cinco avisos y `truncated=false`. Las fechas explícitas de publicación van del 2023-01-16 al 2026-06-16; la caducidad explícita va del 2026-12-31 al 9999-12-31 (este último es el valor publicado por la sede).
- La cobertura incluye avisos de empleo, subvenciones, fiestas y otras materias sin filtro temático. Los campos originales de órgano/origen se conservan como categoría y procedimiento cuando constan. No se asignan fechas no publicadas.
- El listado inicial no presenta control de paginación ni un enlace separado de archivo. Se comprobó el formulario oficial de fechas con el intervalo 01/01/2000–06/12/2026; devolvió las mismas cinco referencias. Por ello, no se halló un archivo histórico independiente ofrecido por este tablón. `read_anuncios` sigue enlaces oficiales «Siguiente» si aparecen y marca truncamiento ante bucles, fallos intermedios o límite de páginas.
- Los PDFs se publican desde el mismo host de la sede municipal. No se consultaron ni incorporaron el BOP provincial general ni servicios de contratación independientes; no son el tablón municipal.

## Planeamiento / proyectos

No se verificó un feed municipal fiable e independiente para inventario de planeamiento o proyectos. El tablón sí contiene publicaciones sobre asuntos urbanísticos, que se capturan junto con el resto de avisos; no se convierten en un feed de proyectos. Por esta falta de fuente verificable, `proyectos.enabled` permanece en `false`. `licencias.enabled` y `schedule.enabled` también están desactivados, y `geocode.jitter_missing` es `false`.

## Captura y validación

- Evidencia local: `evidence/anuncios.jsonl` (5 filas) y `evidence/anuncios_state.json` (`complete: true`, `clicks: 0`).
- Pruebas deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_carrion_de_los_cespedes` (2 pruebas correctas), cubriendo un aviso no urbanístico y navegación de dos páginas simulada.
- Captura en vivo: `municipio.anuncios_runner.update` con `manifest._output_dir` establecido en `evidence/`; resultado `status=ok`, 5 avisos.

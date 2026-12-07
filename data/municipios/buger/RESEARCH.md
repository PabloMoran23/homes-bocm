# Búger: fuentes municipales

## Tablón de anuncios

- Tablón vigente de la Seu Electrònica Gestiona: <https://buger.sedelectronica.es/board/>. Consultado con acceso público de solo lectura el 2026-12-06. Se leyó la lista mediante el lector compartido Gestiona (una página expuesta; sin botón de más resultados en la respuesta recibida): 3 anuncios, todos con título, expediente, procedimiento, categoría, descripción y fecha explícita. Fechas registradas: 2026-12-04, 2026-10-21 y 2026-08-06. El lector devuelve URL de vista previa y UUID del documento.
- Archivo municipal de anuncios: <https://ajbuger.net/ca/anuncis>. Su índice enlaza 7 fichas públicas; se visitó el índice y las 7 fichas. El recorrido no encontró paginador adicional. Las 7 fichas publican título, fecha de publicación y enlaces a los documentos descargables. Las fechas son 2021-11-03, 2021-10-25, 2021-02-18, 2021-01-19, 2020-11-26, 2020-11-25 y 2020-09-02. La versión castellana <https://ajbuger.net/es/anuncios> contiene las mismas fichas, por lo que no se vuelve a contar como fuente distinta.
- La captura live `municipio.anuncios_runner.update` con `manifest._output_dir=evidence/` produjo 10 registros (3 del tablón y 7 del archivo), sin errores ni truncamiento. `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` conservan la evidencia estructurada de la lectura. Los anuncios del archivo no incluyen categoría ni procedimiento explícitos en sus fichas; no se asignaron. El código de estado para toda captura nueva permanece `pendiente`.

## Planeamiento y otras fuentes

- No se verificó un feed municipal fiable y separado de planeamiento urbanístico. El portal institucional y el archivo de anuncios no presentan un inventario de planeamiento con alcance verificable, así que `proyectos.enabled` queda en `false`. Las menciones a urbanismo que aparezcan en el tablón se capturan como anuncios sin convertirlas en un feed de proyectos.
- El perfil del contratante del ayuntamiento y el Butlletí Oficial de les Illes Balears pueden servir para búsquedas complementarias, pero son servicios separados y no se incorporan a esta captura municipal. El boletín general no es un espejo dedicado al municipio.

## Validación

- `python -m unittest municipio.test_buger`: 2 pruebas correctas. Cubren un anuncio no urbanístico, fechas/adjuntos, paginación del archivo y unión de fuentes.
- Captura live realizada con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`; estado `ok`, 10 filas, `truncated=false`.

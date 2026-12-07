# Cocentaina — INE 03056

## Fuentes oficiales verificadas

- Tablón municipal Gestiona: https://cocentaina.sedelectronica.es/board/ — HTTP 200. La cabecera indica «Mostrando: Todos» y presenta selector/listado de anuncios. El lector compartido siguió el botón Wicket «Mostrar más» hasta que desapareció. No se encontró un archivo histórico separado ni filtros de fechas en la interfaz pública revisada; el tablón expone los anuncios visibles vigentes.
- Sede electrónica: https://cocentaina.sedelectronica.es/ — origen oficial de la sede.
- Urbanismo municipal: https://www.cocentaina.es/es/urbanismo/licencias-de-obras/normativa — índice de documentos normativos y urbanísticos; enlaza PGOU, planeamiento y proyectos/documentos. Es útil para consulta, pero no presenta un registro completo de expedientes de planeamiento con ciclo de vida y fechas que pueda tratarse como feed de proyectos.
- Planificación Generalitat Valenciana/VAERSA: https://desarrollo.vaersa.org/Planificacion/DetallePlanesMunicipio/56 — ficha oficial con código INE 03056 y listados temáticos (PIF, PLPIF, LOTUP y PLQ). No es un feed general de expedientes de planeamiento municipal; no se ha mezclado con el tablón.
- PGOU municipal: https://www.cocentaina.es/upload/files/urbanisme/normativa/Plan-General.pdf — documento de normas urbanísticas enlazado desde el índice municipal.

El BOP de Alicante y la plataforma de contratación son servicios generales independientes. No se incluyen como capturas separadas; los anuncios municipales publicados/enlazados en el tablón sí se conservan como filas de ese tablón.

## Captura de anuncios

`anuncios.board_url` apunta al tablón oficial y usa `municipio.gestiona_board` compartido. Captura local ejecutada con `municipio.anuncios_runner.update` y `manifest._output_dir` establecido en `evidence/`.

- Estado: `ok`, 22 anuncios, 1 clic Wicket, `truncated: false`, `complete: true`.
- Páginas: página inicial y una respuesta AJAX de «Mostrar más»; no hubo fallos ni repetición de página.
- Categorías originales: Bandos 8, Anuncios 6, Órganos de gobierno 3, Ordenanzas y reglamentos 3, Empleo Público 2. Se incluyen avisos de empleo, fiscalidad, órganos de gobierno, normativa y otras materias sin filtro temático.
- Fechas explícitas de publicación: 22/22; intervalo observado 2025-02-13 a 2026-12-04. Fechas de fin: ninguna expuesta en las filas. Los registros tienen título, URL de documento/preview y UUID; expediente en las filas donde el tablón lo publica (21/22); procedimiento en 12 anuncios. Las descripciones se conservan cuando están presentes.
- IDs: los genera el lector común con host de sede y UUID del documento; no dependen del orden de listado.
- La interfaz revisada no ofrece archivo histórico separado. La captura representa el listado «Todos» que expone el tablón durante esta lectura, no una afirmación de archivo histórico íntegro.

## Cobertura de planeamiento y otros registros

No se comprobó un feed fiable y completo de expedientes de planeamiento municipal, por lo que `proyectos.enabled` permanece `false`. El índice urbanístico municipal y la ficha temática VAERSA se dejan como referencias para investigación posterior, separados de anuncios. `licencias.enabled` también es `false`: no se verificó un registro público completo de licencias concedidas. No se declara incompleto el tablón por no incorporar feeds generales provinciales o de contratación.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cocentaina`: 3 pruebas pasaron; incluye un anuncio de empleo no urbanístico y recorrido de dos páginas simulado.
- Captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; estado completo con 22 filas.
- No se escribieron sitios externos, bases de datos ni servicios de publicación.

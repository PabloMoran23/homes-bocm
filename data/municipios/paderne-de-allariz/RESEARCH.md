# Investigación: Paderne de Allariz (32055)

## Fuentes de anuncios verificadas

- Tablón oficial de la sede electrónica (Gestiona): https://padernedeallariz.sedelectronica.gal/board/ . Responde como tablón Gestiona y se lee con `municipio.gestiona_board.read_board` compartido. En la captura del 2026-12-06 devolvió 6 anuncios en una página, `clicks=0`, sin truncar. Cada anuncio tenía título, URL de documento/preview, fecha de publicación, expediente, procedimiento (`Procedemento Xenérico`), categoría original (`Axudas e Subvencións` o `Anuncios`) y descripción. Fechas observadas: 2026-02-10 a 2026-11-29. No se asignó fecha de fin sin evidencia.
- Archivo municipal oficial de Bandos: https://padernedeallariz.net/category/bandos/ . Se recorrieron todas las 7 páginas: `/category/bandos/`, y `/category/bandos/page/2/` a `/category/bandos/page/7/`. La última contenía 2 entradas; las otras seis, 10 cada una. Se capturaron 62 entradas, sin filtro de materia, mediante la categoría completa del archivo. Cada una aporta título, URL de publicación, fecha (cuando el HTML `time` la documenta), texto resumido cuando está presente y adjuntos municipales enlazados. Fechas documentadas: 2025-01-29 a 2026-11-25. Hay solapamiento temporal y deduplicación por URL estable.
- También se comprobó la página municipal https://padernedeallariz.net/bandos/ (lista de Bandos, 65 artículos expuestos) y se comprobó que la categoría de archivo paginada es la vía que hace explícita la navegación de todo el histórico. El portal enlaza la sede como “Sede Electronica”. No se encontró una réplica oficial separada alojada en una diputación.

## Captura y cobertura

Captura local requerida ejecutada mediante `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/` el 2026-12-06. Resultado: `status=ok`, 68 filas únicas, 7 páginas visitadas de WordPress más el tablón de la sede, `truncated=false`, estado `complete=true`. Los 68 registros quedan `clase=pendiente` para clasificación posterior. La página de la sede añadió 6 y el archivo Bandos 62; no se filtró por empleo, normativa, contratación, subvenciones, planeamiento ni ningún otro tema. Evidencia conservada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Los avisos de la sede ofrecen expediente, categoría, procedimiento y descripción cuando aparecen en el listado. Las entradas web aportan categoría Bandos y datos de publicación, pero no en todos los casos una descripción extensa o adjuntos. Los documentos adjuntos se conservan cuando aparecen como enlaces en la entrada. No se inventan fechas ni metadatos ausentes.

No se incorporó el BOP de Ourense general ni una plataforma separada de contratación: son feeds provinciales/externos, no el tablón municipal ni un espejo oficial dedicado. Se informa de ellos como feeds aparte, no como omisión de la cobertura municipal.

## Planeamiento y otros feeds

Se revisó la sección municipal https://padernedeallariz.net/proxectos-realizados/ . Publica actuaciones y proyectos diversos (incluidas subvenciones y actividad social), no un inventario fiable y dedicado de expedientes de planeamiento urbanístico. Por ello `proyectos.enabled=false`; la cobertura de proyectos/planeamiento queda sin feed municipal verificado. `licencias.enabled=false`, `schedule.enabled=false` y `geocode.jitter_missing=false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_paderne_de_allariz` ejecutado con éxito (2 pruebas: aviso no urbanístico y paginación del archivo).

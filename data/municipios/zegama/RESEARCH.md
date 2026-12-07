# Zegama: investigación de anuncios y planeamiento

Captura pública y de solo lectura realizada el **2026-12-06**. Las páginas HTML, los JSONL y el estado de captura se conservaron en `evidence/`.

## Fuentes de anuncios

1. [Tablón municipal de Zegama](https://www.zegama.eus/es/tabl%C3%B3n-de-anuncios): es la página oficial «Tablón de anuncios». En la única página consultada había **20 documentos** y no había controles de siguiente página ni un archivo del tablón. Se recorrieron todas las tarjetas, sin filtrar materia ni fecha. Las 20 tenían fecha mostrada y enlace PDF. La categoría fuente fue `IRAGARKIEN TAULA` en 19 y `AURREKONTUA` en una. La página no expone descripción, expediente ni procedimiento para esas entradas. Las fechas normalizadas van de **2025-01-08** a **2026-09-21**.
2. [Exposición pública de Zegama en la sede electrónica de Gipuzkoa](https://erakunde.egoitza.gipuzkoa.eus/?De=02515): réplica oficial municipal alojada por la Diputación Foral de Gipuzkoa. La página respondió correctamente con el mensaje explícito «Ez da espedienterik aurkitu» (no se encontraron expedientes): **0 registros** en esta lectura, listado vacío confirmado.
3. [Ofertas de empleo público de Zegama en la sede electrónica de Gipuzkoa](https://erakunde.egoitza.gipuzkoa.eus/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/025?idioma=es): listado dedicado al municipio enlazado desde su sede. Incluye **4 convocatorias** y se visitó también la página de detalle de cada una. Se capturaron expediente, título/procedimiento, enlaces a documentos, fecha de publicación en el Boletín Oficial de Gipuzkoa (**2022-12-30**) y periodo de inscripción cuando estaba indicado (2023). No se encontraron controles de paginación en el listado.

La unión deduplicada del lector produjo **24 anuncios**, con 24 IDs y URLs únicos, 24 fechas explícitas y 48 enlaces a archivos. La ejecución real de `municipio.anuncios_runner.update` terminó con `status=ok`, `truncated=false`, `complete=true`, 24 filas y cero clics de paginación. Todos los registros quedaron con `clase=pendiente` para clasificación posterior.

La fecha que muestra la ficha municipal se conservó como fecha publicada, junto con su texto original. En tres fichas, el título indica fechas de enero de 2026, pero la fecha visible del listado es de enero de 2025 (`2025-01-08`, `2025-01-09` y `2025-01-15`). No se corrigió esa discrepancia por inferencia.

## Planeamiento

La página municipal [Arau subsidiarioak eta beste hirigintza tresna batzuk](https://www.zegama.eus/eu/arau-subsidiarioak) publica una lista verificable de instrumentos de planeamiento: un estudio de detalle de Santa Bárbara y dos documentos de las normas subsidiarias. El adaptador conserva los **3 registros** por separado en la salida normal de proyectos, con las fechas de página **2025-01-01** y **2025-11-10**, sus categorías fuente y sus documentos PDF. No se publica geometría vinculada, por lo que `publication_ready=false`; no se inventaron coordenadas.

## Límites y enlaces relacionados

- No se encontró un archivo histórico ni paginación en el tablón municipal ni en los listados de empleo. Se capturó lo que las páginas oficiales exponen actualmente.
- El [perfil del contratante municipal](https://www.zegama.eus/eu/kontratatzailearen-profila) enlaza a licitaciones y contratos; es un servicio de contratación separado, fuera del tablón municipal de anuncios. El BOG general también queda fuera; los anuncios municipales y sus PDF enlazados sí se capturan desde los listados municipales anteriores.
- La página pública de planeamiento se usa como feed de proyectos y se mantiene separada de anuncios. `licencias.enabled=false`, `schedule.enabled=false` y `geocode.jitter_missing=false`.

## Evidencia y validación

`evidence/` contiene capturas HTML de los tres listados, las cuatro páginas de detalle de empleo, la página de planeamiento, `anuncios.jsonl`, `anuncios_state.json` y `proyectos.jsonl`.

Prueba determinista ejecutada con el intérprete local solicitado:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_zegama
Ran 4 tests — OK
```

Los tests cubren un anuncio no urbanístico, preservación de categoría/adjunto, lectura y deduplicación de páginas sucesivas, metadatos de empleo y los registros de planeamiento.

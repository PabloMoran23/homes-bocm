# Coles — investigación de fuentes y captura

## Tablón municipal

- Fuente oficial: [Taboleiro de anuncios da Sede Electrónica do Concello de Coles](https://concellodecoles.sedelectronica.gal/board/).
- La web municipal enlaza a esta sede electrónica; la sede identifica al titular como Concello de Coles. El tablón usa el formato Gestiona. Se configura el lector compartido (`anuncios.enabled: true`, `anuncios.board_url`), que lee la tabla sin filtrar por materia y mantiene las categorías y procedimientos originales.
- Captura local ejecutada con `municipio.anuncios_runner.update` el 2026-12-05 UTC. Resultado: `status=ok`, 5 avisos, 0 clics de paginación, `truncated=false`, estado `complete=true`. Una página visitada (`/board/`); la respuesta no ofreció botón/cursor de más publicaciones ni archivo público separado. Evidencia JSONL y estado: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; respuesta HTTP original preservada en `evidence/coles-board-source.html`.
- La sede presenta actualmente avisos expuestos, incluidos empleo público, edictos, ordenanzas y subvenciones. No se halló un archivo histórico público adicional; el BOP de Ourense es una gazeta provincial general y no se agrega como feed municipal independiente. El perfil de contratante enlazado desde la sede es un servicio de contratación aparte, fuera de esta captura. No se afirma que esas fuentes independientes sean feeds omitidos del tablón.
- Campos disponibles en esta captura: título/documento, expediente, procedimiento, categoría, descripción, fecha de publicación y URL de previsualización oficial. No se observó fecha de fin en la tabla. Los cinco registros tienen fecha: 2026-12-02, 2026-12-01, dos de 2026-11-16 y 2026-10-08. Los originales publicados permanecen con `clase: pendiente` para clasificación posterior.

## Otros feeds municipales

No se verificó una fuente municipal pública y fiable de inventario de planeamiento urbanístico. Por ello `proyectos.enabled: false`; la captura íntegra del tablón incluye cualquier aviso urbanístico que se publique allí. `licencias.enabled: false`, `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_coles` — 3 pruebas correctas, incluida una publicación no urbanística y paginación de más de una página.

# Breña Baja: fuentes y captura

## Anuncios oficiales

- Fuente consultada: [tablón de anuncios de la sede electrónica municipal](https://bbaja.sedelectronica.es/board/). La web municipal enlaza el servicio como «Tablón electrónico de anuncios»; la sede y el tablón usan Gestiona. Se configuró el lector compartido `municipio.gestiona_board.read_board` sin filtros por tema, categoría o fecha.
- También se verificó la [página de inicio de la sede](https://bbaja.sedelectronica.es/info.0), que expone los anuncios recientes y «Más publicaciones», y conduce al mismo tablón. No se encontró un archivo histórico de avisos separado ni otro tablón municipal oficial. La sede no expone fechas para avisos fuera de exposición; no se incorporó el BOP provincial general ni el portal de contratación independiente.
- Captura real de `municipio.anuncios_runner.update` el 2026-12-07 UTC: estado `ok`, **7 avisos**, 0 clics de paginación, 1 página visitada, `truncated=false` y `complete=true`. Los 7 registros incluyen empleo/censo, anuncios de procedimiento sucesorio y publicaciones municipales de planes; todos quedan `pendiente` para clasificación compartida.
- La sede documenta fecha de publicación en los 7 registros, del **2026-10-02 al 2026-12-04**. Mantiene además título, expediente, procedimiento («Procedimiento Genérico» o «Certificados o Informes»), categoría («Anuncios»), descripción, ID de documento y URL oficial de vista previa. No se informó fecha de fin.
- Evidencia local del lector: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Planeamiento / salida normal

- Se verificó la [página municipal del Plan General de Ordenación](https://bbaja.es/esp/index.php/ayuntamiento/pgou). Indica que el PGO fue aprobado definitivamente el **2004-06-30** y publicado en el BOC el **2004-09-22**. Publica documentos y planos del PGO mediante enlaces de descarga. El adaptador conserva 29 enlaces oficiales de documentos/plano como inventario municipal; no les asigna fechas individuales ni geometría.
- Esto es una fuente verificable de planeamiento, no un registro de proyectos/obras actuales. El feed se conserva en `proyectos.enabled: true`, con `publication_ready: false` y `geometry_status: unavailable`. Evidencia local del inventario capturado: `evidence/proyectos.jsonl`.
- No se verificó un registro público municipal de licencias; `licencias.enabled: false`. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_brena_baja` ejecutó 3 pruebas: conservación de un aviso no urbanístico, lectura de dos páginas del tablón y extracción estable de documentos PGO.

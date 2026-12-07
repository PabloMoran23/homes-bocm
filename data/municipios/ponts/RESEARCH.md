# Ponts: fuentes y captura

## Fuentes oficiales consultadas

- [Tauler d'anuncis de la Seu Electrònica de Ponts](https://ponts.eadministracio.cat/board/): fuente primaria configurada. La sede pública emplea el tablón ePublico/Wicket con carga incremental «Mostrar más». Devuelve filas de todas las categorías, sin filtros por tema ni fecha.
- [Tauler d'edictes i anuncis de Transparència de Ponts](https://seu-e.cat/ca/web/ponts/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis): página oficial municipal alojada por AOC/seu-e.cat. Es un espejo/entrada de transparencia para edictos y anuncios municipales; no se capturó como un feed separado porque su contenido consultado es una página descriptiva y no expone otro listado autónomo.
- [Seu electrònica en la web municipal](https://www.ponts.cat/serveis/seu-electronica) y [tràmits municipals](https://www.ponts.cat/tramits): accesos oficiales útiles. La página municipal de sede también enlaza la [Plataforma de Serveis de Contractació](https://contractaciopublica.cat/), servicio de contratación independiente que queda fuera de esta captura. No se incluyó el BOP de Lleida general.

## Resultado reproducible

Captura pública en 2026-12-06 mediante `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`:

- Estado: `ok`; 10 avisos, 1 petición «Mostrar más», `truncated=false` y `complete=true`.
- Páginas: página inicial y una respuesta Wicket de continuación; la segunda confirmó que no quedaban más filas.
- Fechas de publicación visibles en el tablón: 2026-09-15 a 2026-12-03. No hay columna de fecha de fin en la lista, así que no se asignó.
- Metadatos de origen disponibles: documento/título, expediente, procedimiento, categoría, descripción, fecha de publicación y enlace de vista previa del documento. Los valores originales se guardan sin filtrado; el pipeline marca la clasificación como `pendiente`.
- Hay avisos ajenos a urbanismo, incluidos procesos selectivos, una nota informativa sobre la tasa de residuos y un informe de fiscalización de cuentas. También aparecen publicaciones de planeamiento/proyectos y prevención de incendios.
- Evidencia conservada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

La sede `/info.0` redirigió en bucle al probarla directamente. La ruta pública `/board/` sí respondió con HTTP 200 y ofreció el tablón completo. El buscador del tablón permite consultas, pero no se identificó un archivo histórico distinto; la captura cubre el tablero expuesto en la fecha de lectura. El listado inspeccionado contiene solo avisos vigentes/expuestos, por lo que la cobertura no afirma recuperar anuncios retirados ni archivos no publicados por la sede.

## Planeamiento y otros feeds

No se verificó un feed municipal fiable y estructurado de expedientes de planeamiento que permita producir registros normales de proyectos; por eso `proyectos.enabled=false`. Los avisos urbanísticos publicados siguen entrando por la captura íntegra del tablón. Licencias y calendario quedan desactivados.

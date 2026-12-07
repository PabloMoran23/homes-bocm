# Argoños: fuentes oficiales y cobertura

## Fuentes de anuncios

1. **Tablón de la sede electrónica (Gestiona):** <https://aytoargonos.sedelectronica.es/board/>. Es el tablón oficial municipal y se lee con `municipio.gestiona_board.read_board`, que conserva categoría, procedimiento, expediente, descripción y fecha publicada, y pagina mediante la sesión Wicket cuando aparecen más resultados.
2. **Sección «Tablón de anuncios» de la web municipal:** <https://ayuntamientoargonos.es/#tablon>. El bloque de portada presenta entradas municipales; sus enlaces llevan al archivo público de la categoría **noticias-ayto**: <https://ayuntamientoargonos.es/category/noticias-ayto/>. Se recorren todas sus páginas con «Entradas más antiguas», se deduplican enlaces repetidos con la portada y se lee cada artículo para conservar la fecha de publicación, el texto y enlaces a ficheros cuando constan. No se aplican filtros temáticos.

No se encontró una réplica municipal dedicada alojada por la diputación ni un archivo histórico expuesto en el tablón Gestiona. La web municipal sí ofrece el archivo paginado `noticias-ayto`, que se incluye por su conexión explícita con el bloque «Tablón de anuncios» de la portada. No se encontró un inventario oficial fiable y completo de planeamiento; por eso `proyectos.enabled` permanece en `false`. Los anuncios de categoría Urbanismo que aparezcan en los tablones sí forman parte de la captura general. Licencias y agenda permanecen desactivadas.

## Captura local

Captura en `evidence/` mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a ese directorio:

- **41 registros:** 9 del tablón Gestiona y 32 artículos únicos de la web municipal. La portada mostró 10 tarjetas; las 10 aparecen dentro de las 32 entradas del archivo y se deduplicaron por URL.
- **Páginas:** tablón Gestiona, 1 página inicial y 0 clics Wicket adicionales; web municipal, 1 portada, 6 páginas del archivo y 32 páginas de artículo. Las 6 páginas del archivo se recorrieron hasta el final, sin ciclos ni errores.
- **Estado:** `complete: true`, `truncated: false` en `evidence/anuncios_state.json`.
- **Fechas:** el tablón Gestiona aporta fecha explícita para sus 9/9 registros, entre `2025-01-07` y `2026-12-02`. El archivo de la web aporta fecha para 28/32 artículos, entre `2025-07-01` y `2026-11-27`; cuatro páginas no exponían fecha de publicación y se dejan sin fecha.
- **Metadatos:** los 9 anuncios Gestiona conservan expediente, procedimiento, categoría original y descripción. Los 32 artículos web conservan la categoría `noticias-ayto` y la descripción disponible; 12 artículos exponen en conjunto 23 enlaces a ficheros, incluidos como adjuntos. Los artículos web no exponen expediente ni procedimiento en su archivo o página.
- Las nuevas filas quedan con `clase: pendiente`, listas para clasificación posterior.

La captura y el estado están guardados en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. La página oficial de contratación <https://aytoargonos.sedelectronica.es/contractor-profile-list> y el Boletín Oficial de Cantabria <https://boc.cantabria.es/> son enlaces útiles para consulta independiente; no son fuentes municipales dedicadas del tablón y no forman parte de esta captura.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_argonos` ejecutó 5 pruebas y terminó correctamente. Se cubren una publicación ajena a Urbanismo, extracción de fecha/categoría/texto/adjunto, paginación del archivo público y paginación simulada del lector Gestiona.

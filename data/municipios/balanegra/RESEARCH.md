# Balanegra: fuentes y captura

## Fuentes oficiales comprobadas

- Tablón vigente de la Sede Electrónica municipal (Gestiona): <https://balanegra.sedelectronica.es/board/>. Es la fuente principal y usa el lector Gestiona compartido, que recupera el listado expuesto mediante sus páginas AJAX sin filtrar por materia.
- Tablón antiguo municipal alojado en la web de Diputación de Almería: <https://www.balanegra.es/Servicios/cmsdipro/index.nsf/tablon_view_entidad_rol.xsp?p=Balanegra>. Es un archivo/listado dedicado al Ayuntamiento, no el BOP provincial. En la lectura del 2026-12-06 devolvió página de desafío anti-bot (scripts `bobcmn`/`TSPD`) en vez del listado. Queda como brecha de cobertura y la captura se marca incompleta; no se interpreta como archivo vacío.
- Un documento individual enlazado desde ese tablón histórico muestra que los avisos municipales antiguos tienen páginas propias, por ejemplo <https://www.balanegra.es/Servicios/cmsdipro/index.nsf/tablon.xsp?documentId=EEF73D47DB39AFAEC12580F000392B22&p=Balanegra>. La lista y sus documentos no se pudieron recorrer anónimamente de forma fiable.
- La sede actual enlaza el perfil de contratante y el portal de transparencia. Son servicios separados, no tableros municipales adicionales identificados en esta revisión; no se agregaron como feeds paralelos. El BOP de Almería es un boletín general y queda fuera del alcance de captura.

## Captura viva

Se ejecutó `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. El lector visitó el tablón vigente, obtuvo 8 avisos en la página inicial (0 llamadas «Mostrar más») y preservó sus documentos en `evidence/anuncios.jsonl`; estado en `evidence/anuncios_state.json`. El estado indica `complete: false` porque el archivo oficial alojado por Diputación respondió con el desafío descrito arriba. IDs son los IDs Gestiona estables basados en la sede y el documento.

Los datos fuente incluyeron título, URL de previsualización, expediente, descripción, procedimiento, categoría original y fecha de publicación para los 8. Fechas observadas: 2025-02-03, 2026-01-08, 2026-11-25 (2), 2026-12-01 y 2026-12-02 (3). Categorías: Empleo Público (6), Ordenanzas y reglamentos (1), Anuncios (1). Procedimientos: Selecciones de Personal y Provisiones de Puestos (5), Disposiciones Normativas (1), Subvenciones Solicitadas a Otra Administración (1) y Acceso a la Información Pública (1). Los registros se guardan pendientes de clasificación.

El tablón vigente no necesitó paginar en esta lectura. Las pruebas deterministas simulan dos páginas y verifican que el lector compartido conserva avisos de empleo y normativa, además de fecha y enlace documental.

## Planeamiento y otros feeds

No se encontró un inventario municipal fiable y actualizable de planeamiento: las páginas públicas consultadas identifican la sede y servicios, pero no exponen un feed verificable de instrumentos/proyectos urbanísticos. Por ello `proyectos.enabled` y `licencias.enabled` quedan en `false`; `schedule.enabled` queda en `false` y `geocode.jitter_missing` en `false`. No se inventan coordenadas ni fechas. El portal BOJA y el BOP pueden publicar asuntos relacionados con Balanegra, pero son boletines generales y no forman parte del tablón municipal.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_balanegra` — 2 pruebas correctas.

# Brozas: fuentes municipales

Verificación realizada el **2026-12-06** mediante acceso público de solo lectura.
El portal no requirió autenticación para los tablones y páginas capturados.

## Anuncios

Se consultaron las tres listas oficiales que enlaza o mantiene el Ayuntamiento:

1. [Tablón de anuncios de la sede electrónica](https://brozas.sedelectronica.es/board/), una sede Gestiona. Se leyó la lista vigente con el lector compartido. En la captura había **1 anuncio**: “Compromiso del Ayuntamiento de Brozas con DTI”, expediente `250/2025`, procedimiento “Procedimiento Genérico”, categoría “Anuncios”, fecha de publicación `2025-09-09`, con descripción publicada.
2. [Tablón de Anuncios del portal municipal](https://www.brozas.es/tablon-de-anuncios), archivo oficial mantenido en el portal municipal. La consulta de archivo con `delta=500` devolvió **217 fichas**; la paginación con delta reducido también expone cursores, y el adaptador recorre páginas si la respuesta supera el tamaño solicitado. Se capturaron **215 avisos únicos** después de deduplicar dos fichas que repiten las referencias `BOP-2018-1912` y `BOP-2018-1913`. Las fechas explícitas van de `2014-01-28` a `2026-11-29`. Hay referencia/expediente oficial en 157 fichas y enlaces a documentos provinciales en 197. La ficha suele exponer título, fecha y enlace al PDF del BOP, pero no categoría, procedimiento ni descripción tabulada; esos campos no se inventan.
3. [Brozas Informa / Bando Móvil](https://bandomovil.com/brozas), servicio público enlazado desde la sede y presentado como canal municipal de noticias, eventos y comunicados. La lista visible contenía **25 publicaciones**, con fechas `2026-11-04` a `2026-12-04`; se leyeron sus fichas públicas. Se conservaron las categorías originales, las descripciones y 11 enlaces de imagen/adjunto disponibles. No se encontraron controles públicos de paginación o archivo en esa lista.

El resultado en `evidence/anuncios.jsonl` contiene **241 avisos únicos**, con IDs estables y únicos: 1 de Gestiona, 215 del archivo municipal y 25 de Bando Móvil. Las 241 fechas de publicación provienen de las páginas fuente y están en ISO `YYYY-MM-DD`. Todas las capturas quedan como `pendiente` para clasificación posterior.

Páginas leídas en la captura: tablón Gestiona (1); listado de archivo municipal (1) y sus fichas (217); lista Bando Móvil (1) y sus fichas (25). El estado del runner registra 244 clics adicionales, `complete: true`, `truncated: false` y `rows: 241` (el clic inicial de la página Gestiona no se contabiliza como clic de paginación).

El portal de la sede enlaza el [Boletín Oficial de la Provincia de Cáceres](https://bop.dip-caceres.es/bop/) como publicación oficial general. No se rastrea su índice general, que queda fuera del alcance municipal; sí se conservan los PDF enlazados en las fichas del tablón municipal. El [Perfil del Contratante](https://www.brozas.es/perfil-del-contratante) remite a contratación separada y no se trata como tablón municipal. El portal ofrece además la página de [Urbanismo, Obras públicas y Medioambiente](https://www.brozas.es/urbanismo), con apartados informativos y un enlace al PGOU, pero no un inventario o feed fiable de nuevos expedientes de planeamiento; por eso `proyectos.enabled` permanece en `false`.

## Cobertura y límites

La captura del 6 de diciembre de 2026 fue accesible y no tuvo errores de página, bucles ni topes alcanzados. El archivo municipal se pidió con un delta superior a su volumen publicado; el lector mantiene recorrido por cursor para futuras respuestas paginadas. Bando Móvil solo expone la lista pública actual de 25 entradas y no mostró archivo ni paginación, así que no se atribuye cobertura de publicaciones históricas que el servicio no ofrece en esa página. No se incluyen feeds provinciales generales ni servicios externos de contratación.

## Validación

`python -m unittest municipio.test_brozas` pasó (3 tests). La captura en vivo se ejecutó mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`; resultado: 241 filas, 244 clics, `truncated: false`.

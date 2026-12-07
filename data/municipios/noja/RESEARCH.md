# Noja: fuentes y captura municipal

## Fuentes revisadas

- Tablón oficial de la Sede Electrónica de Noja (Gestiona): <https://noja.sedelectronica.es/board/>. Fuente principal de anuncios municipales expuestos. El listado incluye los campos disponibles de título, expediente, procedimiento, categoría, descripción, fecha de publicación y enlace de vista del documento. Configurado con el lector compartido `municipio.gestiona_board`.
- Inicio de la sede electrónica: <https://noja.sedelectronica.es/>. Identifica el mismo tablón en la navegación y muestra publicaciones recientes. No expone un segundo archivo oficial distinto del tablón.
- Portal institucional, sección de anuncios municipales: <https://ayuntamientodenoja.es/portal/> y categoría <https://ayuntamientodenoja.es/portal/category/anuncio/>. Es un canal institucional de noticias y avisos, no un espejo integral del tablón ni una gaceta oficial; el alcance de esta captura sigue el tablón oficial Gestiona. Se conserva como enlace útil para avisos editoriales y convocatorias municipales.
- Ordenanzas publicadas en el portal institucional: <https://ayuntamientodenoja.es/portal/ordenanzas/>. Catálogo informativo de ordenanzas; no es un tablón de publicaciones ni expone un archivo general de anuncios.
- Boletín Oficial de Cantabria (BOC): <https://boc.cantabria.es/>. Es el boletín general de la comunidad, no un archivo dedicado exclusivamente a Noja; queda fuera del alcance de captura como fuente separada.
- Perfil de contratante enlazado desde la sede: <https://contrataciondelestado.es/>. Servicio general e independiente de contratación; queda fuera del alcance de captura.

## Captura en vivo

Lectura realizada el 2026-12-06 mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. El lector compartido solicitó únicamente `https://noja.sedelectronica.es/board/`: obtuvo 6 avisos en la página inicial, realizó 0 solicitudes de «Más publicaciones» y confirmó el fin del listado (sin control `more_results`). Resultado: 6 avisos, `truncated=false`, estado completo para los elementos actualmente expuestos por el tablón.

En la lectura, el rango de fechas de publicación explícitas fue 2026-04-06 a 2026-11-27. Los seis registros traen título, expediente, procedimiento, categoría, descripción, fecha de publicación, UUID del documento y URL oficial de vista previa; no se observaron fechas de fin ni enlaces de adjuntos separados en las filas. El conjunto contiene bandos, ayudas/subvenciones y exposición de ordenanza, entre otros. No se aplican filtros de materia, categoría o antigüedad.

El tablón no mostró enlace o control de archivo histórico. Por ello, `complete=true` indica que se leyó todo el listado público que el propio tablón presenta en esta sesión; no acredita un archivo histórico externo. Los avisos ya retirados del tablón no son accesibles desde el listado leído.

Los resultados y el estado de la captura local se preservan en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Planeamiento y cobertura

No se encontró en el portal municipal un feed o inventario fiable de expedientes/proyectos de planeamiento con registros y documentos públicos que permita una salida normal de proyectos. Las páginas oficiales consultadas ofrecen trámites de licencia, ordenanzas y noticias, no un inventario de planeamiento. Se configura `proyectos.enabled=false`; cualquier anuncio de planeamiento expuesto en el tablón general queda incluido en anuncios. `licencias.enabled=false` porque no se verificó un registro público de licencias concedidas. No se activa calendario y no se añaden coordenadas inferidas.

## Pruebas

`python -m unittest municipio.test_noja` verifica extracción de un aviso no urbanístico con metadatos de origen y recorrido determinista de varias páginas del lector compartido.

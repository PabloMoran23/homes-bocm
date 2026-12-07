# Cuevas del Becerro — INE 29048

## Fuente y cobertura de anuncios

Tablón municipal oficial: <https://cuevasdelbecerro.sedelectronica.es/board/>. La sede se identifica como esPublico Gestiona; el manifiesto activa el lector compartido `municipio.gestiona_board`, que conserva todos los anuncios sin filtros y sigue el control “Más publicaciones” cuando está presente.

La portada oficial <https://cuevasdelbecerro.sedelectronica.es/> también muestra tres avisos recientes y enlaza al tablón completo. Es un resumen del mismo tablón, no una fuente adicional. La ruta tentativa `/board/archive` respondió HTTP 404. La opción de menú “Archivo” pertenece al catálogo de trámites y no es un archivo de anuncios. No se encontró una réplica municipal dedicada en el portal de la Diputación; `https://sede.malaga.es/cuevasdelbecerro` redirige al portal provincial genérico. No se incluyen el BOP de Málaga general ni la Plataforma de Contratación del Sector Público, que son feeds separados.

Captura en vivo realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`: **18 avisos**, **0 páginas adicionales / clics**, `truncated=false` (lectura completa según el tablón). En la tabla consultada se suministran título, expediente, procedimiento, categoría, descripción y fecha explícita de publicación; el lector guarda esas fechas en ISO. El resultado contiene 13 entradas de “Órganos de gobierno”, 2 de “Anuncios”, 1 de “Ayudas y Subvenciones” y 2 de “Urbanismo”. Las fechas publicadas observadas abarcan de 2025-12-12 a 2026-12-03. Las URLs de documento son los enlaces oficiales `preview-document` de Gestiona; no se infieren fechas de fin cuando no aparecen en la tabla.

La página actual no expone un control de archivo ni de paginación. Esto documenta el estado observado, no garantiza que la plataforma mantenga accesible el histórico de avisos retirados. La portada limita su resumen a tres; no se usa como sustituto del tablón.

## Planeamiento y otros flujos

La Junta de Andalucía ofrece SITUA/VITUA y una consulta del planeamiento por municipio: <https://www.juntadeandalucia.es/organismos/viviendajuventudyordenaciondelterritorio/areas/urbanismo/situa.html> y <https://ws132.juntadeandalucia.es/situadifusion/pages/search.jsf>. SITUA documenta el acceso a instrumentos vigentes y en tramitación, pero en esta revisión no se verificó un feed municipal automático fiable y reproducible para capturar actuaciones o novedades de planeamiento; por ello `proyectos.enabled=false`. La consulta del planeamiento y los anuncios oficiales de aprobación siguen siendo enlaces útiles para investigación posterior. No hay un registro público municipal de licencias verificado; licencias y agenda se mantienen desactivadas. No se registran coordenadas.

## Validación

La prueba unitaria verifica extracción de un aviso de órgano de gobierno (no urbanismo), conservación de categoría/procedimiento/fecha y paginación simulada del lector Gestiona con páginas múltiples. La captura en vivo se hizo con el comando Python solicitado y salida en el directorio de evidencia del trabajo.

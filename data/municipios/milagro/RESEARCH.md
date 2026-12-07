# Milagro — fuente y cobertura

## Anuncios

Captura unión sin filtros temáticos ni temporales de dos fuentes oficiales:

1. Tablón activo Gestiona: <https://milagro.sedelectronica.es/board/>. En la lectura del 2026-12-07 se usó `municipio.gestiona_board.read_board`, que mantiene la sesión Wicket y sigue «Mostrar más» hasta el final/capacidad. Se conservaron los documentos, categorías, procedimientos, fechas, expediente y descripción que el lector compartió.
2. Archivo municipal de la categoría exacta «TABLÓN DE ANUNCIOS DEL AYUNTAMIENTO»: <https://milagro.es/category/avisos-del-ayuntamiento/tablon-de-anuncios-del-ayuntamiento/>. Es un archivo público WordPress con paginación y páginas individuales de avisos; se recorren sus enlaces `Siguiente`, se lee cada ficha para adjuntos y se conserva la fecha editorial explícita. Incluye avisos de empleo, ordenanzas y los demás asuntos publicados bajo esa categoría. No se restringe por título o fecha.

Las dos fuentes se unen por título normalizado y fecha de publicación explícita para evitar dobles capturas; el registro conserva URL y adjuntos de ambas. La categoría original del archivo se mantiene. No se incorpora el BON general ni la plataforma de contratación como feed independiente: son servicios generales ajenos al tablón municipal. La sede enlaza al Boletín Oficial de Navarra como recurso, pero no ofrece allí un archivo dedicado a Milagro que sea un tablón municipal adicional.

## Planeamiento / proyectos

Fuente oficial verificada: API pública del Sistema de Información Urbanística de Navarra (SIUN), índice de instrumentos de planeamiento general y ficha de instrumento: <https://administracionelectronica.navarra.es/SIUN_Consulta/#/instrumentos/PG> y <https://administracionelectronica.navarra.es/SIUN_Consulta/#/instrumento/16929>. El índice devuelve el Plan General Municipal vigente de Milagro (SIUN id 16929); la ficha informa aprobación definitiva 2011-09-12 y enlaces a los documentos/capas disponibles. El adaptador conserva ese registro en `proyectos`; no inventa geometría. Es una cobertura de planeamiento vigente, no una captura de licencias ni de todos los proyectos de obra.

## Cobertura comprobada (2026-12-07)

La captura con `municipio.anuncios_runner.update` terminó con `complete=true`, `truncated=false` y 89 filas: 29 del tablón Gestiona y 60 entradas del archivo WordPress. Gestiona visitó la portada y siguió 2 respuestas Wicket de paginación (29 anuncios); el archivo recorrió sus 10 páginas (portada y `/page/2/` a `/page/10/`) y abrió las 60 fichas públicas. En total fueron 73 páginas/respuestas: una portada y dos respuestas Wicket, diez índices y sesenta fichas de avisos. Todos los registros acreditaban fecha de publicación, entre 2020-12-24 y 2026-12-01; los 60 del archivo conservaban categoría y descripción, 59 tenían uno o más adjuntos. De Gestiona se conservaron categoría, procedimiento y expediente cuando presentes (29 registros); 16 tenían categoría «Anuncios», 8 «Empleo Público», 3 «Órganos de gobierno», 1 «Bandos» y 1 «Ordenanzas y reglamentos». Las filas quedan como `pendiente` para clasificación posterior. Se mantuvieron dos avisos Gestiona distintos que comparten título y fecha porque sus UUID de documento no coinciden.

La comprobación en vivo del API SIUN devolvió un Plan General Municipal vigente (id 16929), con fecha definitiva 2011-09-12 y 18 enlaces a documentos/cartografía.

El resultado capturado y el estado de paginación se conservan en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Los elementos del archivo sin fecha HTML explícita quedan sin fecha. Un fallo de página, detalle/adjunto, ciclo o tope mantiene lo recuperado con `truncated=true`; un tablero vacío sin confirmación explícita de la fuente tampoco se considera completo.

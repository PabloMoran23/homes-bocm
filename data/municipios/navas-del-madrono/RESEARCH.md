# Navas del Madroño: fuentes y captura

## Anuncios

Fuentes oficiales revisadas:

- Tablón vigente de la Sede Electrónica Gestiona: <https://navasdelmadrono.sedelectronica.es/board/>. La página de inicio de la sede enlaza este tablón. Se leyó con `municipio.gestiona_board.read_board`; la lectura del 6 de diciembre de 2026 encontró 2 anuncios, en una página, sin botón de páginas adicionales. Sus filas conservan expediente, procedimiento, categoría, descripción, fecha de publicación y enlace de vista del documento.
- Canal municipal Bando Móvil: <https://www.bandomovil.com/navasdelmadrono>. La propia sede lo ofrece como “BANDO MÓVIL NAVAS DEL MADROÑO”. Su archivo público ofrece las páginas 0 a 132; se visitaron las 133 páginas anunciadas, sin errores ni límite alcanzado. El canal publica avisos y comunicaciones de varias categorías, por lo que se captura entero y no se filtra por tema. La unión con Gestiona queda deduplicada por título, fecha y descripción.

La captura ejecutada con `municipio.anuncios_runner.update` el 6 de diciembre de 2026 terminó con `complete: true`, 3.205 anuncios únicos y `truncated: false`. El detalle se conserva en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Son 2 filas Gestiona y 3.203 Bando Móvil; el intervalo documentado de publicación es 2020-06-01 a 2026-12-04. Las 3.205 filas llevan fecha, título, categoría original y descripción visible. Bando Móvil no proporciona expediente ni procedimiento en su listado; 1.283 filas enlazan 1.551 adjuntos. Los avisos de Gestiona conservan sus expedientes y procedimientos cuando constan. Todas las filas conservan URL pública de origen y los avisos recién capturados quedan `pendiente` de clasificación.

La portada de la sede también muestra una selección reciente del mismo tablón, no un archivo distinto. No se encontró un archivo histórico adicional de Gestiona. Se revisó el Portal de Transparencia de la sede (<https://navasdelmadrono.sedelectronica.es/transparency>), que ofrece documentos agrupados por materias (62 bajo Urbanismo en la lectura consultada); es un repositorio general de transparencia, no un segundo tablón o archivo de edictos. La sección municipal “Publicaciones oficiales” (<https://www.navasdelmadrono.es/publicaciones-oficiales>) no devolvió contenido accesible en la comprobación directa (HTTP 403). La sede y el canal Bando Móvil enlazado desde ella son alternativas oficiales verificables para avisos y publicaciones municipales.

El BOP de Cáceres (<https://bop.dip-caceres.es>) es un boletín provincial general, sin un archivo exclusivo del Ayuntamiento; queda fuera del conjunto municipal, igual que los servicios de contratación independientes. Son referencias útiles para edictos insertados por obligación legal, pero su omisión no es un hueco del tablón municipal.

## Planeamiento / proyectos

Se verificó el registro público oficial de instrumentos de planeamiento de la Junta de Extremadura, SITEX: <https://sitex.juntaex.es/SITEX/ptofiguras/ripu>. La página de registro se leyó completa y permitió identificar 10 instrumentos registrados cuyo ámbito es exactamente Navas del Madroño. Se consultó el detalle público de cada instrumento para conservar los trámites con sus fechas, estado, referencia y documentos oficiales disponibles. Además, se revisaron las fichas SITEX en trámite del Plan General Municipal (<https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/37426>) y del Plan Territorial Tajo-Salor (<https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/39826>), que incluye a Navas del Madroño entre sus municipios.

La salida local de estos feeds contiene 12 figuras: 10 registros municipales y 2 fichas en trámite. Los trámites fechados abarcan 2005-01-26 a 2025-04-16; el PGM muestra su último trámite publicado el 2023-04-27. Se guardan los documentos enlazados en `evidence/proyectos.jsonl`; no hay geometrías de proyecto verificadas y `publication_ready` queda en `false`. Por ello `proyectos.enabled` permanece activo con SITEX como fuente verificada.

La sección municipal de urbanismo (<https://www.navasdelmadrono.es/urbanismo>) expone en la vista indexada un título de modificación de las Normas Subsidiarias, pero la lectura directa devolvió HTTP 403 y no permitió comprobar una lista paginada o un archivo propio. SITEX aporta el registro público reproducible como alternativa oficial. El DOE (<https://doe.juntaex.es>) y el BOP publican documentos de expedientes de planeamiento, pero son gacetas generales, no otro archivo municipal de proyectos.

## Cobertura y límites

- Anuncios: lectura completa de las páginas visibles en ambas fuentes; no se encontraron errores, topes ni ciclos (`anuncios_state.complete: true`). El archivo Bando Móvil comienza en la página más antigua expuesta, con publicaciones desde 2020-06-01.
- Planeamiento: SITEX da acceso al registro y a las fichas consultadas, no a geometrías verificadas ni necesariamente a todos los documentos históricos de cada expediente; únicamente se publican los enlaces documentales que SITEX muestra.
- Licencias y agenda: desactivadas por no haberse verificado un registro público fiable de licencias concedidas o una programación municipal que justifique un feed.

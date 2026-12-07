# Etxarri Aranatz: fuentes municipales

## Cobertura de anuncios

La captura consulta, en modo público y de solo lectura, estas fuentes oficiales:

1. [Tablón electrónico de la sede](https://etxarriaranatz.egoitzaelektronikoa.eus/board/), sede esPublico Gestiona. Se utiliza `municipio.gestiona_board.read_board`; el lector recuperó 12 avisos vigentes en la primera lectura y una respuesta «Mostrar más». Conserva categoría, procedimiento, expediente, descripción y fecha de publicación de la tabla cuando aparecen, además del enlace de vista previa del documento.
2. Archivo de documentos del [sitio municipal](https://www.etxarriaranatz.eus/es/documentos/11). Se recorrieron todas las páginas accesibles de las 16 categorías publicadas en el índice: PEAU/planeamiento (1), Actas (1), Precios públicos (1), Bandos (11), Edictos (28), convocatorias de pleno (3), Boletín municipal (3), Solicitudes y matrículas (1), Presupuestos/tasas/impuestos (1), Ordenanzas/normativa (3), Planes de urbanismo (1), Subvenciones/contrataciones (1), Euskara (1), Municipio (1), Agenda cultural (1) y Escuela de Música (1). Resultado: 496 registros de documento tras deduplicar enlaces repetidos dentro del archivo. Cada registro conserva título, categoría, texto descriptivo disponible, página de origen y adjuntos.
3. [Archivo de boletines municipales](https://www.etxarriaranatz.eus/es/boletines-municipales): 3 páginas y 23 documentos. Coinciden con entradas de la categoría municipal «Boletín municipal» y quedan deduplicadas en la unión.
4. [Noticias municipales](https://www.etxarriaranatz.eus/es/noticias): 229 páginas, 914 publicaciones. Se conservan las fechas explícitas de cada tarjeta, el enlace al artículo y los adjuntos visibles.
5. [Ofertas de empleo](https://www.etxarriaranatz.eus/es/ofertas-de-empleo): listado oficial de 11 publicaciones. Ocho añaden entradas no repetidas al combinarlo con Noticias; las coincidencias se deduplican por URL de artículo.

El inventario final del live capture contiene **1.430 avisos/documentos**: 12 del tablón electrónico, 496 del archivo de documentos, 914 noticias y 8 publicaciones adicionales del listado de empleo. Los 23 documentos de boletines ya están incluidos en el archivo por categoría. Hay 934 fechas de publicación explícitas (todas normalizadas a `YYYY-MM-DD`); las demás fechas quedan vacías. Ninguna fuente mostró fecha de fin. Los 12 registros del tablón aportan expediente y procedimiento; las páginas municipales aportan descripciones y 631 registros contienen adjuntos.

La lectura terminó con `complete: true` y `truncated: false`; no se observaron páginas fallidas, límites ni ciclos. Los registros nuevos se dejan con `clase: pendiente`. El Boletín Oficial de Navarra general y los servicios independientes de contratación quedan fuera de esta captura por no ser tablones o archivos municipales dedicados; el sitio municipal enlaza además su [transparencia](https://www.etxarriaranatz.eus/es/transparencia), donde se publican contratos, subvenciones y actas, sin un listado adicional de anuncios verificado durante esta lectura.

El JSONL y el estado del live capture están en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Se guardaron 293 páginas HTML públicas (índice y archivos por hash de URL) en `evidence/source_pages/`; el anuncio extraído del tablón, incluida la respuesta AJAX, se conserva en el JSONL.

## Planeamiento, licencias y otras fuentes

La categoría municipal [PEAU: aprobación inicial de modificación del Plan Urbanístico Municipal](https://www.etxarriaranatz.eus/es/documentos/30) ofrece un documento público y constituye el inventario municipal de planeamiento verificado. Por ello `proyectos.enabled` permanece en `true`; el adaptador devuelve ese registro y sus adjuntos. La ficha no acredita fecha de publicación ni geometría, así que ambas quedan sin inventar. No se verificó un registro público fiable de licencias concedidas: `licencias.enabled: false`. `schedule.enabled: false` y `geocode.jitter_missing: false`.


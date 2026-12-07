# Fuencaliente de la Palma: fuentes municipales

## Anuncios

La captura une dos fuentes oficiales municipales, sin filtros por tema, palabra,
categoría o fecha:

1. Tablón electrónico de la sede Gestiona: <https://fuencalientedelapalma.sedelectronica.es/board/>.
   Se lee con `municipio.gestiona_board.read_board`, que sigue la paginación
   Wicket de «Mostrar más» y conserva título, expediente, procedimiento,
   categoría, descripción, fechas y enlace al documento cuando se publican.
2. Archivo municipal dedicado «Anuncios y Editos»:
   <https://fuencalientedelapalma.es/category/anuncios-y-editos/>. El adaptador
   recorre el enlace «Siguientes» hasta la última página y abre cada entrada
   listada para guardar su contenido, categorías, fecha y adjuntos enlazados.

Captura en vivo realizada por `municipio.anuncios_runner.update` el
2026-12-06 UTC, guardada en `evidence/anuncios.jsonl` y
`evidence/anuncios_state.json`:

- 180 avisos deduplicados: 15 del tablón Gestiona y 165 del archivo web.
- 17 páginas del archivo y las 165 páginas individuales enlazadas; el lector
  Gestiona recorrió la lista con 1 llamada «Mostrar más» (incluida en el
  contador `clicks` del estado junto con la paginación web).
- 180/180 tienen fecha de publicación documentada. Rango: 2013-12-03 a
  2026-12-04.
- Las 15 filas Gestiona incluyen expediente, procedimiento, categoría,
  descripción y enlace de documento. Las 165 entradas web incluyen categoría y
  fecha; 152 incluyen texto descriptivo y 70 enlazan uno o más adjuntos.
  Expediente y procedimiento solo están publicados en el tablón Gestiona.
- Resultado del runner: `status=ok`, `truncated=false`, `complete=true`.

El archivo de entradas conserva su histórico visible (17 páginas en la lectura
realizada). No se incluyen el BOP general de Santa Cruz de Tenerife ni servicios
independientes de contratación como si fueran tablones municipales; son fuentes
distintas. Una publicación municipal difundida en ellos queda fuera salvo que
aparezca también en las dos fuentes municipales capturadas.

## Planeamiento

El Ayuntamiento ofrece una sección vigente de Plan General y descarga oficial:
<https://fuencalientedelapalma.es/plan-general/> y
<https://fuencalientedelapalma.es/doc-plangeneral/plangeneral.zip>. El adaptador
mantiene un registro municipal de ese instrumento en la salida normal de
proyectos. La aprobación definitiva también se publicó en el BOC el
2025-12-24: <https://www.gobiernodecanarias.org/boc/2025/254/4390.html>.
No se ha verificado un inventario municipal de proyectos urbanísticos
individuales con geometría; la salida identifica el PGO y el documento oficial,
sin inventar fechas ni geometrías. `licencias.enabled=false` porque no se
localizó un registro público fiable de licencias concedidas.

La página de avisos de la sede y el archivo dedicado son accesibles sin cuenta.
No se intentó acceso autenticado. La clasificación de los avisos queda pendiente
para el flujo compartido.

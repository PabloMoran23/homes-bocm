# Bande: investigación de anuncios y fuentes municipales

## Cobertura confirmada

- **Taboleiro oficial de anuncios (Gestiona):** [https://concellobande.sedelectronica.gal/board/](https://concellobande.sedelectronica.gal/board/). Es el tablón vinculado desde la sede y muestra tabla con documento, expediente, procedimiento, categoría, descripción y fecha de publicación. La captura usa `municipio.gestiona_board` mediante `anuncios.enabled: true`; no hay filtro por categoría, fecha ni palabras.
- **Sede electrónica:** [https://concellobande.sedelectronica.gal/](https://concellobande.sedelectronica.gal/). La sede enlaza al tablón. Su página de inicio `info.0` devolvió una redirección circular durante la comprobación directa, pero el tablón `/board/` respondió públicamente y se leyó correctamente.
- **Sitio municipal:** [https://concellobande.com/gl/](https://concellobande.com/gl/). Publica noticias/actualidad con su propia opción de cargar más y enlaces puntuales a documentos. No es un boletín oficial ni un segundo tablón: se conserva como referencia, pero no se mezcla en la captura de anuncios. El enlace municipal al perfil de contratante conduce a la [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/), servicio de contratación separado y fuera de este alcance.
- **BOP de Ourense:** [https://bop.depourense.es/](https://bop.depourense.es/). Es el boletín provincial general, no un archivo municipal dedicado; queda fuera del conjunto municipal. Las publicaciones del Concello que se replican en el tablón propio sí entran a través de `/board/`.

## Captura viva

Lectura realizada con `municipio.anuncios_runner.update` el 2026-12-06. Resultado: **2 avisos, 0 clics de paginación, `truncated=false`**. El HTML del tablón respondió con dos filas y no expuso botón «Máis publicacións» ni enlaces de paginación/archivo. Fechas explícitas (ISO): 2026-09-08 y 2026-06-01. En ambas filas estaban disponibles expediente, procedimiento, categoría y descripción, además de enlace estable al documento en la sede. Categorías originales: «Axudas e Subvencións» y «Orzamento». La primera publicación es de subvención, por lo que queda acreditado que se captura contenido no urbanístico.

Salida de la captura guardada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. La marca de estado refleja la totalidad de la lista pública que expone el tablón durante esta lectura; no prueba que exista un archivo histórico no enlazado.

## Planeamiento, licencias y alcance

No se encontró un inventario municipal fiable de proyectos/expedientes de planeamiento ni un registro público de licencias: el sitio municipal enlaza servicios y noticias, pero no ofrece un feed sistemático verificable. Por ello `proyectos.enabled: false` y `licencias.enabled: false`. `schedule.enabled` queda desactivado; no se ha verificado agenda oficial de publicaciones. `geocode.jitter_missing` queda en `false`.

Se revisaron las páginas oficiales accesibles y la estructura del tablón. La página de inicio de la sede tuvo redirección circular, pero el endpoint oficial `/board/` funcionó; no se usó acceso autenticado. La búsqueda disponible en el sitio no dio evidencia de un archivo adicional de anuncios municipales. Si el órgano habilita un archivo histórico o un espejo dedicado municipal en el futuro, debe incorporarse como otra fuente sin filtros y con deduplicación.

# Solana de los Barros — fuentes oficiales

## Captura de anuncios

La captura ejecutada el **2026-12-06** combinó, sin filtros por tema ni fecha:

1. [Tablón de la Sede Electrónica Gestiona](https://solanadelosbarros.sedelectronica.es/board/). Se usó `municipio.gestiona_board.read_board`, que conserva categoría, procedimiento, expediente, descripción y fecha original del tablón. Se recorrieron la página inicial y **10** respuestas «Mostrar más» (**11 páginas** en total): **108 anuncios**, todos con fecha de publicación documentada entre **2025-03-04** y **2026-11-20**. Los 108 incluyen procedimiento, expediente, descripción y categoría; 106 conservan la categoría «Empleo Público» y 2 «Anuncios». La fecha final no aparece en esta tabla. Los enlaces de documento apuntan al preview oficial de Gestiona.
2. Archivo oficial [Tablón de anuncios](https://solanadelosbarros.com/categoria/tablon-de-anuncios/) y archivo oficial [Anuncios](https://solanadelosbarros.com/categoria/anuncios/). Se leyeron **1** y **4 páginas**, respectivamente (**5 páginas**); su unión produjo **36 publicaciones únicas** tras deduplicar entradas que aparecen en ambas categorías. Las fechas explícitas abarcan **2024-12-03** a **2026-11-24**. Se preservan las etiquetas de categoría, enlaces de publicación/documento y el resumen cuando la lista lo expone. En esta captura 26 tenían resumen; ninguna indicaba expediente o procedimiento en la lista. No se encontró un enlace de adjunto separado en los elementos listados.

La unión contiene **144 IDs únicos** (108 de Gestiona y 36 del archivo web). `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` conservan la salida de la captura local; el estado registra `complete: true`, 144 filas y 13 acciones de paginación (10 en Gestiona y 3 en el archivo Anuncios). Las categorías y procedimientos originales se mantienen, y todas las filas quedan `pendiente` para clasificación posterior.

El portal web incluye otras categorías temáticas, pero no se trataron como feeds independientes: «Anuncios» y «Tablón de anuncios» son los archivos oficiales de publicaciones enlazados desde la página municipal, y el tablón de la sede constituye la lista electrónica principal. El [BOP de Badajoz](https://www.dip-badajoz.es/bop/) es un boletín provincial general, no un espejo municipal dedicado; el servicio independiente de contratación tampoco forma parte de este alcance.

## Planeamiento, licencias y calendario

La sede municipal menciona el Plan General Municipal, pero no se verificó un feed público fiable de planeamiento con publicaciones consultables y cobertura estable. Por ello `proyectos.enabled` queda en `false`; la captura de anuncios sigue recogiendo cualquier aviso de urbanismo que figure en los tablones. No se verificó un registro público fiable de licencias concedidas (`licencias.enabled: false`) ni un calendario municipal programado (`schedule.enabled: false`).

## Cobertura observada y límites

Las dos fuentes respondieron por HTTP público de solo lectura durante la captura, con **cero páginas fallidas** y `truncated: false`. Se recorrieron todas las páginas accesibles de esos listados en esa fecha. El tablón Gestiona expone anuncios en exposición y no ofrece en la tabla consultada un archivo histórico; el archivo web municipal complementa esa lectura, pero su propio historial visible no prueba cobertura completa desde el inicio del municipio. No se filtraron anuncios por su contenido. No se consultaron el BOP provincial general ni el portal de contratación independiente, que están fuera del alcance definido.

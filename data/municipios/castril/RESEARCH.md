# Castril (18046): fuentes y cobertura

## Anuncios oficiales

- Tablón oficial de la sede electrónica (Gestiona): <https://castril.sedelectronica.es/board/>.
- La web municipal enlaza el mismo tablón en su inicio: <https://www.castril.es/Inicio/>. No encontré un segundo listado o espejo municipal independiente.
- Se utiliza el lector compartido `municipio.gestiona_board`; el manifest fija `anuncios.enabled: true` y la URL oficial.
- La lectura en vivo del 2026-12-06 visitó una página del tablón y no necesitó llamadas «Mostrar más» (0 clics). Capturó 5 filas, sin duplicados, con `truncated: false` y `complete: true`. La salida local está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Fechas de publicación expresas recibidas por el lector: 2026-12-04, 2026-11-06, 2026-09-22, 2025-01-20 y 2010-12-20. Ninguna fila expuso fecha de fin. Las filas contienen título, URL de vista previa del documento, expediente, procedimiento, categoría original y descripción cuando estaban publicados; la sede no muestra adjuntos separados en la tabla. El procedimiento/categoría se conserva sin clasificar y los registros quedan `pendiente`.
- La captura incluye materias distintas de urbanismo, por ejemplo «Lista candidatos Jurado hasta 31_12_2026» (procedimiento «Procedimiento Genérico», categoría «Anuncios»). No se aplican filtros de materias, categorías ni fechas.
- El tablón público no mostró control de archivo histórico ni paginación en esta lectura. La opción «Archivo» de la portada de la sede no expuso un archivo adicional del tablón. Por tanto, `complete` describe todas las filas visibles en el tablón público consultado; no acredita documentos retirados u ocultos fuera de ese listado.

## Planeamiento / proyectos

- La página municipal «Plan de ordenación urbana» enlaza el expediente oficial de Transparencia: <https://www.castril.es/ayuntamiento/plan-de-ordenacion-urbana/> → <https://castril.sedelectronica.es/transparency/6d4fe625-7f26-466b-8e13-a1da280524ac/>.
- Se verificó el feed en vivo: 69 documentos PGOU con título y URL oficial de vista previa, en 4 páginas (la inicial y 3 cargas AJAX «Mostrar más»). El adaptador reúne los documentos en un registro de proyecto independiente de los anuncios, sin inferir fecha, geometría o estado de aprobación. La captura local quedó en `evidence/proyectos.jsonl`.
- El expediente presenta documentos técnicos y de tramitación del PGOU, incluidos normas urbanísticas, memoria, estudio arqueológico, informes y propuestas. No es un inventario de obras municipales ni una fuente verificada de licencias concedidas.

## Límites y otras fuentes

- Licencias y calendario: desactivados; no se verificó un registro público fiable de licencias concedidas ni un feed oficial de ejecución programada. `geocode.jitter_missing` permanece en `false`.
- El perfil de contratante municipal remite a la Plataforma de Contratación del Sector Público (<https://contrataciondelestado.es/>). Se conserva como enlace útil, pero es un servicio de contratación separado, no se incorpora al tablón municipal.
- El Boletín Oficial de la Provincia de Granada (<https://bop.dipgra.es/>) es una gaceta provincial general. No se mezcla con la captura del tablón ni se considera que su omisión deje incompleto el tablón municipal.
- Fuente adicional para comprobar el enlace municipal al perfil de contratante: <https://www.castril.es/ayuntamiento/perfil-del-contratante/>.

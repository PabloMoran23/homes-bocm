# Alozaina: investigación de anuncios y cobertura

## Fuentes oficiales consultadas

- Tablón municipal oficial (Diputación de Málaga): https://sede.malaga.es/alozaina/tablon-de-anuncios/
- Sede electrónica de Alozaina: https://sede.malaga.es/alozaina/
- Enlace a la sede publicado en el sitio municipal: https://www.alozaina.es/9057/sede
- Web municipal: https://www.alozaina.es/

El tablón es una lista dedicada al Ayuntamiento de Alozaina alojada por la
Diputación de Málaga, por lo que entra en el alcance municipal. No es el BOP
provincial general. El sitio municipal redirigió las dos URLs consultadas a
respuestas HTTP 202 sin cuerpo durante esta investigación; por ello se utilizó
la sede oficial, accesible públicamente con HTTP 200.

## Lectura y cobertura verificadas

La sede muestra una tabla `card-list-table` titulada como tablón de anuncios,
con fecha, título, unidad tramitadora, descripción y acción de consulta de
documentos. Se recorrieron todas las filas visibles: **2 avisos** en una página.
No se encontró paginador, enlace a página siguiente, filtro, archivo histórico
ni segunda lista municipal de anuncios en la página, la sede o el índice de
navegación. Las variantes de consulta `?pagina=2`, `?page=2`, `?offset=10`,
`?limitstart=10` y `?start=10` no ofrecieron otra página con avisos. El lector
sigue enlaces oficiales de página siguiente si se publican en el futuro y
marca `truncated` ante bucles, topes, fallos de páginas o fallos de metadatos de
adjuntos.

El canal de comunicación municipal Bandomovil publica avisos informativos y
enlaza el tablón para bases oficiales, pero no es el tablón ni un espejo oficial
del registro completo de publicaciones. Se deja como enlace útil, fuera del
conjunto de anuncios oficiales capturados: https://www.bandomovil.com/alozaina
El BOP de Málaga general y la plataforma de contratación separada también
quedan fuera del conjunto por alcance; se mencionan como fuentes relacionadas,
no como carencias del tablón: https://www.bopmalaga.es/ y
https://contrataciondelestado.es/.

## Captura local de referencia

La captura en vivo se ejecutó con `municipio.anuncios_runner.update` y el
directorio de salida dirigido a `evidence/`. Resultado: **2 avisos**, **0
clics de paginación**, `truncated: false`, `complete: true`.

| Fecha publicada | Título según el tablón | Metadatos de documento expuestos |
| --- | --- | --- |
| 2026-11-27 | Bases y convocatoria para la selección Técnico/a Superior de Gestión, Seguimiento y Justificación de Proyectos Subvencio | 4 adjuntos; fechas documentadas 2026-11-18 y 2026-11-27 |
| 2026-10-29 | Anuncio | 1 adjunto; fecha de documento 2026-10-14 |

El segundo aviso es de aprobación provisional de una ordenanza fiscal, un
ejemplo de publicación no urbanística. El tablón no ofrece campos separados de
categoría, procedimiento ni fecha de fin; esos valores se dejan vacíos. Las
descripciones, la unidad tramitadora y los nombres/IDs de documentos se guardan
cuando el sitio los expone. En conjunto se expusieron cinco documentos, con
nombre, nombre de archivo, fecha e identificador. La descarga de documentos
está implementada por la sede como POST a un endpoint oficial con token público,
no como una URL GET permanente.

Las copias de evidencia se guardan en `evidence/`: HTML del listado y
respuestas JSON del endpoint oficial de metadatos de documentos. La lectura no
utiliza palabras clave, categorías o fechas para descartar publicaciones.

## Planeamiento, licencias y otras fuentes

La Junta de Andalucía publica información de instrumentos de planeamiento a
través del Sistema de Información Territorial y Urbanística; los registros
consultados reflejan instrumentos vigentes/modificaciones, no un feed fiable de
proyectos municipales en curso que cumpla el output normal de proyectos.
`proyectos.enabled` queda en `false` por esa limitación. No se verificó un
registro abierto y completo de licencias concedidas, así que `licencias.enabled`
también queda en `false`. Horarios y geocodificación faltante permanecen
desactivados; no se infieren fechas ni coordenadas.

Fuentes autonómicas útiles para consultar el planeamiento publicado:
https://www.juntadeandalucia.es/ y
https://www.juntadeandalucia.es/medioambiente/daepu/.

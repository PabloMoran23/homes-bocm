# Tejeda: fuentes y cobertura

## Tablón municipal

Fuente primaria: [Tablón de anuncios de la sede electrónica de Tejeda](https://tejeda.sedelectronica.es/board/), una sede esPublico Gestiona. El manifest configura `anuncios.enabled: true` y esa URL oficial; por tanto, el capturador compartido Gestiona conserva todos los anuncios visibles, sin filtrar por materia, categoría ni fecha. Las nuevas capturas quedan pendientes de clasificación.

Se revisó también la portada oficial de la [sede electrónica](https://tejeda.sedelectronica.es/), cuyo resumen de anuncios enlaza los documentos del tablón. La página `/board/` es el listado oficial dedicado. En la lectura del 2026-12-06 se recorrió una página, no se encontró botón «Más publicaciones» ni paginador, y el lector devolvió `truncated: false`. No se encontró un archivo histórico o un segundo tablón municipal enlazado desde la lista o su navegación. La captura cubre los cuatro documentos que el tablón expuso en esa lectura; no permite afirmar que la sede ofrezca un archivo histórico fuera de esa lista.

Resultado del lector compartido (`evidence/anuncios.jsonl`, estado `evidence/anuncios_state.json`): 4 registros, 0 clics de paginación, 4 IDs Gestiona estables. Las fechas y campos son los acreditados por las celdas del listado:

| Fecha de publicación | Título | Categoría | Procedimiento | Expediente | Descripción disponible |
| --- | --- | --- | --- | --- | --- |
| 2026-12-01 | Bando Alcaldía - 54 | Bandos | Certificados o Informes | 24/2026 | Cierre de aparcamiento de Vaguada parte cubierta por evento. |
| 2026-11-26 | Bando Alcaldía 52 | Bandos | Certificados o Informes | 24/2026 | Ampliación de horario de Chiringos y Restaurantes con motivo del Encendido de Navidad. |
| 2023-06-27 | DECRETO 2023-0359 [Decreto de Alcaldía] | Órganos de gobierno | Procedimiento Genérico | 1067/2023 | Decreto de delegación de concejalías (Legislatura 2023-2027). |
| 2023-06-27 | DECRETO 2023-0376 [Decreto delegación competencias en Junta de Gobierno Local] | Órganos de gobierno | Procedimiento Genérico | 1067/2023 | Decreto nombramiento miembros de la JGL y delegación de competencias. |

Cada fila tiene enlace oficial de vista previa y UUID documental en la captura. El listado no presentó fecha de fin ni adjuntos separados, así que no se añadieron. La respuesta HTML oficial usada como evidencia se guarda en `evidence/board.html`.

La web municipal publica artículos que enlazan anuncios puntuales de la sede (por ejemplo, el [proceso de consulta de la Ordenanza de Participación Ciudadana](https://tejeda.eu/proceso-de-consulta-publica-previa-a-la-elaboracion-de-la-ordenanza-municipal-de-participacion-ciudadana/)), pero no se identificó allí otro listado municipal completo o archivo que añadir. No se incluye el BOP general de Las Palmas ni el perfil de contratación independiente: son servicios provinciales o de contratación y no espejos dedicados del tablón municipal.

## Planeamiento, licencias y otras fuentes

La [Oficina Técnica municipal](https://tejeda.eu/oficina-tecnica/) ofrece trámites y enlaces de consulta a instrumentos (PGOU, PRUG y PIO); la sección municipal de [descargas y documentos](https://tejeda.eu/descargas-documentos/) publica ordenanzas y normativa. Son referencias útiles para normativa vigente, pero no se verificó un inventario o feed fiable de publicaciones/expedientes de planeamiento que permita una captura normal de proyectos. Por ello `proyectos.enabled: false`; la cobertura de proyectos queda sin ingesta. `licencias.enabled: false`: la Oficina Técnica describe trámites para solicitar licencias, no un registro público de licencias concedidas.

No se encontró otra fuente oficial municipal dedicada que amplíe el tablón, ni se consultaron servicios provinciales generales como sustituto. La sede respondió por HTTP en modo de solo lectura y la captura terminó sin errores ni truncamiento. No se inventan fechas ni coordenadas.

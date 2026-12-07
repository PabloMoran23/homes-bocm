# Villanueva de los Castillejos: fuentes y captura

## Fuentes verificadas

- Tablón oficial de la sede electrónica Gestiona: https://villanuevadeloscastillejos.sedelectronica.es/board/ . El inicio de la sede también presenta avisos recientes: https://villanuevadeloscastillejos.sedelectronica.es/info.0 . Se configura el lector compartido Gestiona, que sigue la paginación Wicket «Mostrar más» y no filtra por tema, categoría ni fecha. Cada aviso conserva el enlace de vista del documento, expediente, procedimiento, categoría, descripción y fecha de publicación si están presentes.
- Revisadas la página municipal [Publicaciones oficiales](https://www.villanuevadeloscastillejos.es/es/ayuntamiento/publicaciones-oficiales/) y [Documentos en exposición pública](https://www.villanuevadeloscastillejos.es/es/gobierno-abierto/portal-transparencia/resultados-de-transparencia/Documentos-en-exposicion-publica-00011/). La primera expone un buscador de publicaciones, no un listado público navegable adicional; la segunda no mostró documentos/listas propios al consultarla. No se consideran fuentes de tablón adicionales. En ambas la lectura directa requirió omitir una cadena TLS localmente no confiable; no se empleó esa lectura insegura en captura.
- El tablón publica avisos que remiten a BOP/BOJA, pero esos boletines generales no son un espejo municipal completo y quedan fuera del alcance. El portal de contratación de Diputación de Huelva (https://pdc.diphuelva.es/LicytalPub/jsp/pub/index.faces?cif=P2107500G) es un servicio de contratación separado, no el tablón ni un archivo oficial del tablón, y no se captura.

## Planeamiento y otras salidas

No se verificó un inventario municipal independiente de instrumentos o expedientes de planeamiento que sirva como feed de proyectos; la sección de exposición pública revisada no ofrecía registros y las noticias generales no se trataron como feed. Por ello `proyectos.enabled: false`. Las licencias y el calendario también quedan desactivados; no se infieren fechas ni coordenadas.

## Captura de evidencia (2026-12-06)

- Fuente consultada: `https://villanuevadeloscastillejos.sedelectronica.es/board/`.
- Páginas: página inicial y 1 respuesta AJAX de «Mostrar más»; el lector concluyó el listado, `truncated=false`.
- Resultado: 39 avisos únicos, incluidos avisos no urbanísticos (por ejemplo, empleo y órganos de gobierno), sin filtros.
- Fechas explícitas de publicación disponibles (ISO): 2025-02-13, 2026-07-06, 2026-10-13, 2026-11-12, 2026-11-13, 2026-11-18, 2026-11-23, 2026-11-24, 2026-11-25, 2026-11-30, 2026-12-01, 2026-12-02 y 2026-12-04. No se rellenaron fechas ausentes. Para la mayoría hay expediente, procedimiento y categoría originales; se conservan cuando están expuestos por el tablón. El lector compartido conserva la vista oficial del documento como URL.
- El resultado íntegro de la ejecución local se guardó bajo `evidence/` mediante `anuncios_runner.update`.
- Cobertura: captura completa de lo expuesto por el tablón en esta lectura. No incluye boletines provinciales/autonómicos generales ni el servicio independiente de contratación, conforme al alcance.

# Rueda (47139): fuentes municipales

## Tablón y avisos

- Tablón oficial enlazado desde la [web municipal](https://rueda.ayuntamientosdevalladolid.es/): [https://rueda.sedelectronica.es/board/](https://rueda.sedelectronica.es/board/). Es una sede Gestiona, por lo que `anuncios.enabled: true` usa el lector compartido y su paginación Wicket. Se captura el listado vigente completo sin separar por categoría. La portada municipal enlaza también “Tablon de Edictos” a esta misma URL; no se encontró un archivo histórico independiente del tablón en esa web.
- La [sede electrónica](https://rueda.sedelectronica.es/) incluye además acceso a transparencia, trámites y perfil de contratante. No se halló un tablero municipal alternativo con publicaciones diferenciadas. La contratación independiente y los boletines provinciales o autonómicos generales quedan fuera del feed municipal; se enlazan para consulta desde la sede.
- La web municipal en el subdominio de la Diputación funciona como espejo del portal: su enlace de tablón vuelve a la sede Gestiona y “Normativa Urbanística” enlaza al registro PLAU, descrito abajo. No es un segundo tablón que deba sumarse.

## Feed ordinario de proyectos

- La web oficial enlaza “Normativa Urbanística” a [PLAU, búsqueda oficial por Valladolid (47) y Rueda (139)](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&pager.sortname=fPublicacion&pager.sortindex=-3&provincia=47&municipio=139). Es el Archivo de Planeamiento Urbanístico y Ordenación del Territorio de la Junta de Castilla y León, no el BOP provincial.
- La consulta verificada devuelve 29 documentos indexados en 2 páginas de 15 y 14 filas; el adaptador sigue el enlace “Siguiente”, valida que permanece en `servicios.jcyl.es`, conserva IDs de documento PLAU, título, libro, instrumento, fechas de publicación y de acuerdo, y el índice oficial de ficheros para los 29. Ambas fechas constan en los 29 registros. El rango de publicación observado es `2006-09-01` a `2024-12-04`; los datos de geometría no están expuestos por el registro capturado.
- La captura local del feed produjo 29 proyectos en 2 páginas, con 29 IDs únicos y enlaces de índice de ficheros oficiales. Representa los registros publicados/indexados por PLAU para el municipio. No implica que cubra expedientes de licencia ni proyectos aún no publicados/indexados. `licencias.enabled` queda desactivado; `schedule.enabled` queda desactivado.

## Evidencia y cobertura observada

- Se consultaron la portada municipal, su enlace al tablón, el tablón Gestiona y la ficha de resultados PLAU. URL de consulta del tablón: [https://rueda.sedelectronica.es/board/](https://rueda.sedelectronica.es/board/).
- La lectura local con el lector compartido visitó 1 página (0 clics “Mostrar más”), produjo 1 aviso y no marcó truncamiento. El aviso observado es “BASES CONCURSO DE POSTRES 2026 definitivo”, categoría original “Anuncios”, procedimiento “Procedimiento Genérico”, expediente `741/2026`, fecha de publicación `2026-11-27`, descripción “Información y bases concurso de Repostería Villa de Rueda 6 de diciembre”. Es un aviso no urbanístico. Su enlace de documento es [https://rueda.sedelectronica.es/preview-document/ba1bc8ff-af99-45a4-a89e-04ba580fc943](https://rueda.sedelectronica.es/preview-document/ba1bc8ff-af99-45a4-a89e-04ba580fc943).
- No se observaron páginas adicionales en la lectura del tablón en vivo; las pruebas deterministas simulan la paginación del lector compartido para proteger el flujo de páginas múltiples. El sitio muestra anuncios vigentes, no un archivo público consultable en el tablón. Por ello, la completitud se refiere al listado vigente expuesto al momento de la captura, no a publicaciones retiradas.

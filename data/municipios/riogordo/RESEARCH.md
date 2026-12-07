# Riogordo: fuentes de publicaciones municipales

## Tablón municipal

- La sede oficial del Ayuntamiento es [https://sede.malaga.es/riogordo/](https://sede.malaga.es/riogordo/), alojada bajo el dominio de Diputación de Málaga. El inicio enlaza expresamente al [Tablón de anuncios](https://sede.malaga.es/riogordo/tablon-de-anuncios/).
- El tablón público devuelve una tabla con fecha, título, unidad tramitadora, descripción y acción «Ver». El lector consulta la tabla completa sin filtrar por asunto. Cada acción «Ver» se resuelve mediante el endpoint público `obtener_docs.php`; los enlaces a archivos se obtienen del listado oficial de documentos y apuntan al endpoint de previsualización de la sede. Se conserva el identificador de publicación del formulario como identidad estable.
- En la inspección y captura del 2026-12-06, la tabla contenía 5 avisos en una sola página. No aparecían controles de paginación, archivo, filtros ni enlaces a páginas anteriores. Se comprobaron parámetros de página comunes; no produjeron listados alternativos. El adaptador sigue todos los enlaces que el tablón exponga como paginación y marca truncamiento ante páginas fallidas, ciclos o límite de páginas.
- Captura local realizada con `municipio.anuncios_runner.update` y `manifest._output_dir = evidence/`: 5 avisos, 1 página visitada, 5 adjuntos obtenidos, `truncated=false` y `complete=true`. El resultado está preservado en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

| Fecha publicada | Título | Unidad tramitadora | Descripción / adjunto |
| --- | --- | --- | --- |
| 2026-12-03 | PUBLICACIÓN EDICTO Nº PROTOCOLO 784 ACTA REQUERIMIENTO DE INMATRICULACIÓN DE FINCA | Ayuntamiento de Riogordo | Edicto de requerimiento de inmatriculación; 1 adjunto |
| 2026-10-21 | BANDO CAMPAÑA DE SACRIFICIOS Y MATANZAS DE CERDOS | Ayuntamiento de Riogordo | Campaña de sacrificios para consumo familiar; 1 adjunto |
| 2026-02-13 | 20260127_Acta comisión valoración personal Activa | Subvenciones | Acta de comisión de valoración; 1 adjunto |
| 2026-02-05 | Resolución Asentada | Subvenciones | Bases de selección de personal del Programa Activa-T Joven; 1 adjunto |
| 2025-01-02 | EXPOSICIÓN SORTEO BIENAL DE CANDIDATOS AL JURADO 2025-2026 | Ayuntamiento de Riogordo | Exposición del sorteo de candidatos al Tribunal del Jurado; 1 adjunto |

Las fechas anteriores son las mostradas por el tablón y normalizadas a ISO. La sede no presenta un campo separado de categoría, procedimiento o expediente en estas filas; no se infieren. Se conserva la unidad tramitadora cuando está publicada. Los cinco documentos asociados se recuperaron en la captura.

## Otras secciones oficiales revisadas

- [Mapa web](https://sede.malaga.es/riogordo/mapa-web/) y portada: identifican Tablón de anuncios, Portal de Transparencia, Perfil de contratante, Boletines Oficiales y Descarga de Documentación LOU como secciones/servicios relevantes.
- [Portal de Transparencia de Riogordo en Diputación](https://www.malaga.es/gobiernoabierto/portal/entidad/ent-810/riogordo): la sede enlaza a esta página municipal dedicada. La consulta HTTP pública automatizada devolvió estado 202 sin contenido utilizable, por lo que no se pudo validar una lista paralela de avisos o un archivo. No se halló evidencia de que sea un tablón de anuncios; la fuente primaria comprobable es el tablón municipal de la sede.
- [Boletines oficiales](https://sede.malaga.es/riogordo/boletines-oficiales/) enlaza el BOP de Málaga, boletines estatales y autonómicos y el TEU. El [BOP Málaga](https://www.bopmalaga.es/) es el boletín provincial general, no un archivo municipal dedicado; queda fuera del capture conforme al alcance. La sede informa que las notificaciones edictales se publican en el TEU cuando corresponde.
- [Perfil de contratante](https://sede.malaga.es/riogordo/perfil-del-contratante/) remite a la Plataforma de Contratación del Sector Público independiente. Se registra como enlace útil, pero no se incorpora al tablón municipal.
- [Descarga de Documentación LOU](https://sede.malaga.es/riogordo/info-descarga-de-documentacion/) permite descargar archivos grandes usando un código de descarga; no expone un listado o inventario público de avisos o planeamiento.

## Planeamiento y proyectos

No se verificó un inventario municipal navegable y mantenido de proyectos o expedientes de planeamiento que sirva de feed. La sede únicamente ofrece el servicio LOU por código y no publica un registro de planeamiento en el tablón inspeccionado. El portal de transparencia de Diputación no fue legible en la consulta pública descrita arriba. Por eso `proyectos.enabled=false`; no se generan proyectos a partir de avisos aislados.

Como referencia oficial relacionada, el [BOJA del 2021-04-15 publicó el PGOU de Riogordo](https://www.juntadeandalucia.es/boja/2021/70/79), incluyendo la resolución sobre la clasificación del sector UR-13. Es una publicación de la Junta en su boletín general, no un feed municipal de proyectos actualizable. No se usa como sustituto de un registro municipal. La sección de Boletines Oficiales de la sede enlaza también el BOP general, excluido del capture.

## Estado y cobertura

- Captura pública verificada: 5 filas, 5 adjuntos, 1 página, sin truncamiento.
- No se observó un archivo del tablón en la sede; la lectura es del tablón que la página pública expone al momento de captura, no de publicaciones retiradas.
- La página del portal de transparencia enlazada por la sede devolvió HTTP 202 vacío al acceso verificado; no se pudo descartar una lista adicional dentro de esa página. No se reporta el tablón principal incompleto por omitir la contratación independiente o el BOP general.
- No se verificó un registro público de licencias. `licencias.enabled=false`; `schedule.enabled=false` y `geocode.jitter_missing=false` según el alcance del adaptador.

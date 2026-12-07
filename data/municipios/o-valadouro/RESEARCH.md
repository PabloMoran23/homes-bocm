# Investigación de O Valadouro (27063)

## Cobertura de anuncios

Fuente oficial principal: [Taboleiro de anuncios de la sede electrónica de O Valadouro](https://valadouro.sedelectronica.es/board/). Es una sede Gestiona (`valadouro.sedelectronica.es`), configurada con `anuncios.enabled: true`; se usa el lector común sin filtrar por materia, categoría ni fecha. La sede municipal enlaza el tablón bajo “Publicidade”. La página municipal [valadouro.gal](https://www.valadouro.gal/) también enlaza la sede como su canal oficial de trámites/publicaciones.

Lectura real mediante `municipio.anuncios_runner.update` el 2026-12-06, con `manifest._output_dir` en `evidence/`: 11 avisos, 0 clics de paginación, `truncated: false` y `complete: true`. Se visitó `https://valadouro.sedelectronica.es/board/`; todas las 11 filas de la respuesta estaban en la página, sin control “Mostrar máis” ni enlace a una página de archivo. Evidencia de captura: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

La captura incluye distintas materias, por ejemplo vacacións, actividades/cursos, axudas e subvencións, tributos/padrón, electores, cobranza, incidencias de abastecimiento y horarios de hostelería. Conserva los títulos, identificadores Gestiona estables, URL al documento, expediente, procedimiento, categoría y descripción cuando aparecen. Los avisos visibles documentan fechas de publicación entre 2026-02-10 y 2026-12-04; ninguna fila capturada informa fecha final. No se asignaron fechas no acreditadas.

No se encontró un archivo público independiente o espejo dedicado con una lista más amplia: la ruta oficial `/board/` expone el listado vigente y la página revisada no ofrece paginación ni un enlace de archivo. La portada de la sede muestra algunas publicaciones destacadas, pero no es un índice adicional y no se suma para evitar duplicados. El BOP de Lugo es un boletín provincial general (aunque algunos avisos municipales enlazan o citan publicaciones del BOP), y el perfil de contratante es un servicio separado; ambos quedan fuera del alcance de este tablón municipal. La sede ofrece el enlace a su portal de transparencia, que no se identificó como archivo oficial del tablón.

## Planeamiento y otras fuentes

Feed de planeamiento: [página municipal del Plan de Ordenación Municipal](https://www.valadouro.gal/plan-de-ordenacion-municipal/). Acredita la elaboración del PXOM y el procedimiento de evaluación ambiental estratégica, con enlaces a documentos/alternativas. Se conserva `proyectos.enabled: true`; el adaptador registra el expediente sin fechas inventadas ni geometría. La página no publica geometría verificable.

`licencias.enabled: false`: no se verificó un registro público fiable de licencias concedidas. `schedule.enabled: false` y `geocode.jitter_missing: false`.

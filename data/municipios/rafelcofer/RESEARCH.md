# Rafelcofer: fuentes oficiales y captura

Fecha de comprobación: 2026-12-06.

## Tablón municipal

La fuente primaria es el [Tauler d'anuncis de la Seu Electrònica de Rafelcofer](https://rafelcofer.sedelectronica.es/board/), servido por esPublico Gestiona. Se configuró el lector compartido `municipio.gestiona_board`; el manifest fija `anuncios.enabled: true` y esa URL oficial. La respuesta pública fue HTTP 200 y contiene el listado municipal sin filtros por tema, categoría ni fecha.

La captura en `evidence/` visitó 1 página del tablón, leyó 2 avisos, hizo 0 clics de paginación y devolvió `truncated: false` (`complete: true`). La página no presentó el control «Mostrar más» ni una página siguiente. No se encontró un archivo público del tablón enlazado desde esta página. Se conservaron la respuesta HTML del tablón y las dos páginas públicas de vista previa en `evidence/source-pages/`.

Avisos encontrados (fechas ISO tal como aparecen en el tablón):

| Fecha de publicación | Título | Expediente | Procedimiento | Categoría | Descripción |
| --- | --- | --- | --- | --- | --- |
| 2026-12-02 | Anunci bop aprovació inicial pressupost 2027 | 1708/2026 | Elaboració i Aprovació del Pressupost | Pressupost | Aprovació inicial del pressupost de l'exercici 2027 |
| 2015-03-03 | Activitats. Obertura Establiments | Ordenances | Ordenances | Ordenances i reglaments | Ordenança regulador d'obertura d'establiments |

Cada fila tiene una URL pública de vista previa en el tablón; la captura preserva esa URL como `url` y el identificador de documento Gestiona. No se hallaron enlaces de adjunto independientes en esas páginas de vista previa. El aviso de presupuesto es una publicación no urbanística y queda incluido igual que la ordenanza.

La portada de la sede (`https://rafelcofer.sedelectronica.es/`) y su ruta de información (`https://rafelcofer.sedelectronica.es/info.0`) figuran como páginas oficiales expuestas. Durante la comprobación directa ambas redirigían en bucle y no se pudieron leer; el tablón directo sí respondió. No se usan como sustituto del listado completo del tablón. La búsqueda pública devuelve extractos anteriores de esas portadas, no un archivo oficial independiente.

## Boletines y otras fuentes

El [BOP de València](https://bop.dival.es/) publica anuncios del Ayuntamiento, pero es el boletín provincial general, no un tablón municipal ni un archivo de ediciones dedicado exclusivamente a Rafelcofer. Por alcance no se incorpora como feed. Sus avisos enlazan a la sede como referencia; por ejemplo, [BOPV-2026/01041](https://bop.dival.es/bop/downloads?anuncioNumReg=2026%2F01041&lang=es) es una publicación provincial sobre la modificación de la relación de puestos de trabajo. Se deja como enlace útil, sin considerar el feed provincial omitido una incompletitud del tablón municipal. Tampoco se captura el perfil de contratante como servicio separado.

## Planeamiento y proyectos

El [portal municipal](https://www.rafelcofer.es/) enlaza con la [transparencia de la sede](https://rafelcofer.sedelectronica.es/transparency/). Su apartado «Urbanisme, obres públiques i medi ambient» anuncia 352 documentos y requiere interacción Wicket; es una categoría documental amplia, no un inventario verificable de instrumentos de planeamiento o proyectos municipales con registros identificables. Las búsquedas oficiales consultadas no permitieron validar otro feed de planeamiento. Por ello `proyectos.enabled: false`; no se infieren proyectos ni fechas a partir de noticias o de documentos sueltos. `licencias.enabled` y `schedule.enabled` permanecen desactivados y `geocode.jitter_missing` es `false`.

## Resultado de validación local

El 2026-12-06, `municipio.anuncios_runner.update` se ejecutó con `manifest._output_dir` apuntando a `evidence/`: `status=ok`, 2 filas, 0 clics y captura completa. `python -m unittest municipio.test_rafelcofer` terminó con 2 pruebas correctas; cubren un aviso no urbanístico y paginación simulada con dos páginas.

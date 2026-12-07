# Fasnia: fuentes oficiales y cobertura

## Anuncios

- Fuente principal: [tablón de anuncios de la sede electrónica](https://ayuntamientodefasnia.sedelectronica.es/board/), plataforma esPublico Gestiona. Se utiliza `municipio.gestiona_board.read_board` sin filtros por materia, categoría ni fecha. El listado se recorre con el mecanismo «Mostrar más» de Gestiona; cada fila conserva identificador/documento, título, URL de previsualización, expediente, procedimiento, categoría, descripción y fecha cuando la fuente la muestra.
- La web municipal publica también copias y avisos bajo la sección [Tablón de Edictos](https://www.fasnia.com/), con adjuntos PDF. Es un archivo editorial paralelo, no un segundo índice completo verificable: la página observada presenta noticias/entradas, pero no ofrece un índice etiquetado que permita afirmar que contiene todos los avisos expuestos del tablón electrónico. Se conserva como enlace útil y la cobertura no se extiende a noticias generales.
- Enlaces institucionales a [Perfil del contratante histórico (hasta 2018)](https://sedeelectronica.fasnia.com/) y a la [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/). Son fuentes de contratación distintas; no se incorporan al tablón municipal. El BOP de Santa Cruz de Tenerife general tampoco se agrega.

## Planeamiento y proyectos

La [Oficina Técnica municipal](https://www.fasnia.com/oficina-tecnica/) ofrece enlace a la [consulta del archivo de planeamiento del Gobierno de Canarias](https://www3.gobiernodecanarias.org/). La fuente documenta el planeamiento vigente, pero no es un feed de publicaciones de proyectos municipales recientes o en tramitación que se pueda capturar como inventario; por ello `proyectos.enabled` queda en `false`. La página también enlaza el Plan General de Ordenación en la sede electrónica. No se inventan registros de proyectos a partir de esos enlaces.

Licencias y schedule permanecen desactivados. No se verificó un registro público de licencias concedidas ni un feed oficial de ejecución de proyectos. `geocode.jitter_missing` permanece `false`.

## Captura de verificación

Verificación en vivo del 2026-12-06 mediante `municipio.anuncios_runner.update` con salida en `evidence/`. El lector compartido visitó la página inicial y siguió una página adicional («Mostrar más»). Capturó 11 anuncios y reportó `truncated=false` (lectura completa). Las publicaciones documentadas van del 2025-01-01 al 2026-12-03. Las 11 filas tienen URL de documento, título, expediente, procedimiento, categoría, descripción y fecha de publicación; el listado no mostró fecha de fin. No se usa fecha de captura como fecha de publicación. La captura incluye avisos no urbanísticos; por ejemplo, convocatoria del cargo de Juez/a de Paz sustituto/a. Categorías originales: Anuncios (8), Bandos (2), Presupuesto (1).

Cobertura: tablón Gestiona completo en esta lectura. No se afirma que la web municipal de noticias sea un archivo completo, ni se consultan boletines generales o servicios de contratación ajenos al tablón.

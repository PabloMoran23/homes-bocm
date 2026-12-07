# Campillo de Arenas: fuentes municipales

## Tablón oficial de anuncios

- El portal oficial municipal enlaza “Tablón de Edictos” a la [sede electrónica de Campillo de Arenas](https://campillodearenas.sedelectronica.es/board/). La sede usa Gestiona; el adaptador activa el lector compartido con `anuncios.enabled: true` y esa URL oficial.
- Captura en vivo realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`. El lector visitó la respuesta inicial y siguió 8 peticiones AJAX de “Mostrar más” (9 respuestas de listado en total). Recuperó 80 anuncios con IDs de documento únicos y terminó sin truncamiento (`complete: true`, `truncated: false`).
- El listado incluye todas las categorías, sin filtrar por tema. La categoría publicada fue `Anuncios` en 76 avisos, `Ordenanzas y reglamentos` en 2 y `Presupuesto` en 2. Procedimientos originales: Padrón Municipal de Habitantes (Baja), 65; Procedimiento Genérico, 5; Subvenciones Solicitadas a Otra Administración, 3; Elaboración y Aprobación del Presupuesto, 2; y uno cada uno de Cierre y Liquidación del Presupuesto, Disposiciones Normativas, Elecciones, Licencias de Actividad y Aprobación o Modificación de Ordenanza Fiscal Reguladora.
- Los 80 registros incluyen fecha de publicación, expediente, procedimiento, categoría, descripción, UUID de documento y enlace público al documento. Las fechas expresamente publicadas abarcan de 2025-01-08 a 2026-12-02. El tablón no publicó fecha de fin en estos registros. Cada captura conserva la clasificación `pendiente` para el flujo compartido posterior.
- Entre los avisos no urbanísticos figuran “Anuncio BOE baja padrón de habitantes” (procedimiento “Padrón Municipal de Habitantes (Baja)”), además de otros avisos administrativos. No se limitó la captura a urbanismo.
- La sede solo expone el tablón vigente paginado; no se encontró un enlace a archivo histórico en la portada del tablón. No se localizó otro espejo oficial dedicado. El enlace “Tablón de Edictos” del portal municipal conduce al mismo tablón.

## Planeamiento y proyectos

- Se conserva una salida de proyectos separada de los anuncios, basada en el registro oficial de la Junta de Andalucía: [expediente DAEPu 46020, PBOM de Campillo de Arenas](https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/46020). La página acredita la resolución de evaluación ambiental de 2024-10-12, expediente `EA/JA/004/2022`, y enlaza el [Documento de Alcance del Estudio Ambiental Estratégico](https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/downloadFile/bf1b6da3-8d3a-11ef-90a3-af4d9c156c5e). La salida verificada contiene un expediente y no añade fechas ni geometría inferidas.
- El anuncio provincial de 2022 sobre la consulta previa del PBOM citaba la antigua página municipal `https://www.campillodearenas.es/urbanismo/planeamiento-en-elaboracion-pbom/`; esa URL devolvió 404 al revisarla. Por ello, la salida de proyectos queda acotada al expediente PBOM verificable en DAEPu y no se presenta como inventario completo del planeamiento o de todas las actuaciones municipales.

## Fuentes próximas, fuera de esta captura

- El [Boletín Oficial de la Provincia de Jaén](https://bop.dipujaen.es/) publica edictos municipales como parte de su boletín general, no como archivo dedicado al tablón municipal. Se deja como referencia y no se mezcla con la captura del tablón.
- El [Perfil del Contratante](https://contrataciondelestado.es/) es un servicio de contratación independiente enlazado desde el portal municipal. No forma parte de este tablón municipal.
- Evidencia local de la captura de anuncios: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Salida separada del registro DAEPu: `evidence/proyectos.jsonl`.

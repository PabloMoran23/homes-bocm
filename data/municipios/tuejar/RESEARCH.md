# Tuéjar: fuentes y captura municipal

## Tablón oficial

- Fuente principal: [Tablón de anuncios de la sede electrónica de Tuéjar](https://tuejar.sedelectronica.es/board/), alojado en `tuejar.sedelectronica.es` (Gestiona).
- Página municipal de entrada revisada: [Sede Electrónica de Tuéjar](https://tuejar.sedelectronica.es/info.0). Muestra tres avisos recientes que coinciden con los tres primeros documentos del tablón; no es un segundo listado.
- Configuración: `anuncios.enabled: true`, `anuncios.board_url` apunta al tablón oficial y el adaptador usa `municipio.gestiona_board.read_board` para conservar la paginación y la identidad estable de Gestiona. En cada anuncio se consulta además su página pública de vista previa y se guarda el PDF del `iframe` en `adjuntos`.
- No se encontró control de archivo, filtro histórico, paginador ni otra lista municipal de avisos en las páginas públicas revisadas. La sede ofrece la publicación vigente del tablón, no un archivo público verificable de avisos retirados. La portada enlaza también el [perfil de contratante](https://contrataciondelestado.es/wps/portal/licitaciones), servicio separado; no se incorpora al tablón municipal. El BOP de Valencia es un boletín provincial general, no una réplica dedicada del tablón municipal, por lo que queda fuera del alcance.

## Captura de evidencia

Lectura de solo consulta realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` dirigido a `evidence/`:

- Resultado: 8 avisos, 0 clics de paginación, `truncated: false`, `complete: true`; los 8 quedaron como `pendiente` para clasificación posterior.
- Páginas de listado visitadas: el tablón oficial, 1 página. La sede respondió HTTP 200. La portada `info.0` respondió HTTP 200 y contiene 3 vistas previas duplicadas del tablón.
- Páginas de detalle consultadas para adjuntos: las 8 páginas `preview-document` enlazadas desde el listado; se encontró y guardó 1 PDF en cada una. Los registros incluyen URL de vista previa, PDF, título, expediente, procedimiento, categoría, descripción y fecha de publicación cuando aparecía en la fila.
- Fechas de publicación expresas capturadas: 2026-12-02 (2 avisos), 2026-11-25, 2026-11-11, 2026-07-24, 2026-06-18, 2026-05-29 y 2025-01-22. Rango visible: 2025-01-22 a 2026-12-02.
- La evidencia local queda en `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, `evidence/source-board-initial.html` y `evidence/source-home-info.html`.

## Planeamiento y proyectos

- Se revisó la [publicación de la Generalitat sobre la aprobación del Plan General de Tuéjar](https://www.gva.es/en/web/arees/medi-ambient-i-territori/-/asset_publisher/sCvAJqvRL2o0/content/la-comisi%C3%93n-territorial-de-urbanismo-de-valencia-aprueba-el-plan-general-de-tu%C3%89jar/20551182?_liferay_asset_publisher_web_portlet_AssetPublisherPortlet_INSTANCE_sCvAJqvRL2o0_assetEntryId=364942655) y la [ficha municipal de planificación de la Generalitat/Vaersa](https://desarrollo.vaersa.org/Planificacion/DetallePlanesMunicipio/523). Esta última identifica el municipio por el código INE 46247 y publica instrumentos de prevención forestal (PLPIF/LOTUP/PLQ), no proyectos urbanísticos municipales.
- La sede enlaza anuncios urbanísticos cuando los publica; el tablón actual contiene el anuncio de participación paisajística del expediente 528/2025. No se verificó un feed municipal o autonómico completo de proyectos urbanísticos que pueda alimentar `proyectos.jsonl`. El registro autonómico y las páginas de aprobación consultados acreditan instrumentos/documentos, pero no una lista completa, estable y accesible de expedientes de proyectos. Por ello `proyectos.enabled: false`; no se extrapolan publicaciones del boletín general ni expedientes de contratación como feed de proyectos.
- No se verificó un registro público de licencias municipales; `licencias.enabled: false`.

## Cobertura y pruebas

- En la lectura del 2026-12-06 la fuente respondió con todos los registros que ofrece su página de tablón y no presentó paginación ni un archivo. No hubo errores de acceso ni fallos intermedios. La ausencia de avisos retirados anteriores al más antiguo visible no puede resolverse desde la fuente pública actual.
- `python -m unittest municipio.test_tuejar` pasa 2 pruebas: conserva avisos ajenos a urbanismo y fechas/categorías originales, recorre una segunda página simulada y verifica el contrato `BoardResult` y el enlace de adjunto.

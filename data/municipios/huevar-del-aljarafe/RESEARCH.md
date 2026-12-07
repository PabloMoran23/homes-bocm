# Huévar del Aljarafe — INE 41051

Verificación en vivo: 5 de diciembre de 2026.

## Tablón oficial y cobertura

- El portal municipal enlaza «Tablón electrónico» desde su web. El enlace redirige
  a la instancia dedicada de Diputación de Sevilla:
  https://sedehuevardelaljarafe.dipusevilla.es/tablon-1.0/do/entradaPublica?ine=41051
- La página pública identifica el «TABLÓN ELECTRÓNICO DE EDICTOS», la entidad
  41051 y un filtro de asunto «TODOS». No se aplican filtros de asunto, categoría,
  ni fecha. La cuadrícula declara «Registros: 3, mostrando todos» y no presenta
  páginas adicionales en esta captura. Se visitó una página (cero páginas
  siguientes); resultado: **3 edictos**.
- Las columnas disponibles aportan referencia de edicto, asunto/categoría,
  extracto/origen, fecha de publicación, caducidad, tipo sustitutivo y URL de
  documento. La captura conserva las fechas publicadas expresamente: 2026-11-27
  (caduca 2026-12-22), 2026-11-26 (caduca 2026-12-21) y 2026-11-16 (caduca
  2026-12-11). No se encontraron fechas de acuerdo separadas ni expedientes
  literales; la referencia del edicto se conserva en `expediente`.
- La referencia 21 ofrece una acción de consulta de edictos que la sustituyen o
  complementan; referencia 23 aparece en el listado como «Sustitutivo». Se
  incluyeron todas las filas visibles, también la sustituida. El listado público
  no expone un índice histórico separado ni paginación adicional en la respuesta
  comprobada. Los destinos individuales del servlet se conservan como URL; una
  petición anónima directa a uno devolvió un error del servlet, por lo que no se
  afirma haber leído su documento adjunto.
- La web municipal expone además Noticias, con archivo paginado (por ejemplo,
  https://www.huevardelaljarafe.es/es/actualidad/noticias/). Es una sección
  editorial/noticiosa, no el tablón de edictos ni un espejo del mismo: no se
  incorpora como una segunda fuente de anuncios para evitar tratar noticias
  como publicaciones oficiales del tablón. Es una página útil de avisos y se
  enlaza aquí para consulta. El BOP de Sevilla y la plataforma de contratación
  Licytal son servicios generales separados, no espejos dedicados del tablón
  municipal; no se incorporan a esta captura.

## Planeamiento y licencias

No se verificó un registro municipal fiable de proyectos o planeamiento con
expedientes concretos; `proyectos.enabled` permanece desactivado. La web y sede
municipales no ofrecieron un feed fiable de licencias concedidas; licencias y
agenda también están desactivadas. No se inventan coordenadas.

## Validación y evidencia local

- `municipio.test_huevar_del_aljarafe`: 2 pruebas correctas. Comprueban un aviso
  no urbanístico con sus metadatos y una lectura de dos páginas paginadas con
  deduplicación, aunque la captura viva actual expone una sola página.
- Captura real mediante `municipio.anuncios_runner.update`, con
  `manifest._output_dir = evidence/`: estado `ok`, 3 registros, 0 páginas
  siguientes, `truncated: false` / `complete: true`. El JSONL y el estado de la
  captura se conservan en `evidence/anuncios.jsonl` y
  `evidence/anuncios_state.json`.
- No se accedió a contenidos con autenticación ni se escribió en servicios
  externos.

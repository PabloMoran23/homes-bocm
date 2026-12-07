# Investigación: Villanueva del Rosario (29096)

## Fuentes oficiales comprobadas

- **Tablón municipal electrónico (fuente principal y captura)**: [Sede Electrónica del Ayuntamiento](https://villanuevadelrosario.sedelectronica.es/board/). Es una sede Gestiona (`villanuevadelrosario.sedelectronica.es`); se usa el lector compartido `municipio.gestiona_board`, con `anuncios.enabled: true` y esa URL oficial en `anuncios.board_url`.
- **Inicio oficial de la sede**: [Sede Electrónica](https://villanuevadelrosario.sedelectronica.es/info.0), enlaza el tablón y muestra anuncios municipales de materias distintas.
- El tablón es el listado oficial municipal vigente. La interfaz observada ofrece paginación «Mostrar más»; no mostró un archivo público separado que extienda el listado actual.
- Como referencias de planeamiento: [BOJA, modificación puntual del PGOU/NN.SS. de Villanueva del Rosario (2022)](https://www.juntadeandalucia.es/boja/2022/7/20) y el Geoportal Provincial de la Diputación de Málaga con información de instrumentos en redacción. Son referencias oficiales útiles, pero no se verificó un inventario estructurado, vigente y completo de expedientes/proyectos municipales que permita mantener `proyectos` como feed fiable. El BOJA/BOP general no se incorpora al tablón municipal.
- El Perfil de Contratante es un servicio separado de la sede. No se incluye como fuente de anuncios del tablón. Tampoco se captura el BOP de Málaga general; la sede publica enlaces/documentos municipales cuando corresponde.

## Captura y cobertura observada

Lectura pública, anónima y de solo lectura el 2026-12-05 mediante `municipio.anuncios_runner.update`; `manifest._output_dir` apuntó a `evidence/`. Resultado guardado en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

- Resultado: **26 anuncios**, `clicks: 2`, `complete: true`, `truncated: false`.
- Páginas: página inicial y las dos respuestas AJAX sucesivas de «Mostrar más» (3 respuestas/listados en total). El lector deduplicó por ID estable GestIona basado en sede y documento.
- Se incluyeron todas las materias sin filtrar: la captura contiene, entre otros, anuncios de empleo público, padrón/notificaciones, presupuesto, subvenciones, ordenanzas, actuaciones urbanísticas, avisos y documentos de cuentas. La prueba de regresión incluye selección de personal (no urbanismo) y una ordenanza y confirma el avance de una página adicional.
- Fechas de publicación expresas presentes en **26/26** registros; van de **2016-07-22 a 2026-12-03**. La fuente no expone fechas de fin en los 26 registros. Expediente, procedimiento, categoría, descripción y UUID de documento presentes en **26/26**. Los enlaces de documento usan el `preview-document/<UUID>` de la sede; no se extrajeron enlaces de adjuntos internos adicionales.
- El estado de la captura conserva el total y los dos clics. El último día y total reflejan la consulta observada, no una garantía de archivo histórico permanente.

## Cobertura y límites

La captura representa el listado público completo que la sede ofreció durante esta lectura; `complete` se debe a que acabó la paginación sin otro botón «Mostrar más». No se observó un archivo separado desde el que ampliar publicaciones retiradas. Por eso no se afirma cobertura histórica fuera del tablón expuesto. El BOP/BOJA general y la contratación independiente quedan fuera del alcance de este tablón municipal; se citan como vías útiles de consulta, no como omisiones del tablero.

No se encontró un registro de licencias concedidas abierto y completo. `licencias.enabled: false`. `proyectos.enabled: false`: las referencias existentes de planeamiento y el anuncio municipal de reparcelación quedan preservados en anuncios, pero no hay feed municipal de proyectos fiable verificado. `schedule.enabled: false`; geocodificación faltante sin jitter.

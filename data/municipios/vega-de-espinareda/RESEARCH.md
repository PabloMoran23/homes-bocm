# Vega de Espinareda: fuentes y captura

## Tablón municipal

- Web oficial del Ayuntamiento: https://vegadeespinareda.org/
- Su enlace «Tablón de anuncios de la Sede Electrónica» dirige a la sede oficial: https://vegadeespinareda.sedelectronica.es/board/
- La sede identifica la plataforma como esPublico Gestiona. Se configuró `anuncios.enabled: true` y la URL oficial anterior; la captura emplea el lector Gestiona compartido.
- El tablón carga anuncios adicionales mediante «Más publicaciones». No se encontró una opción de archivo público separada en la web municipal ni en la página del tablón. La página del Ayuntamiento enlaza a este tablón como su tablón oficial.
- No se incluye el BOP de León como fuente municipal: es un boletín provincial general, no un espejo municipal dedicado. Es útil para consultas separadas: https://bop.dipuleon.es/ . La sede también enlaza a la Plataforma de Contratación del Sector Público, que es un servicio separado y no forma parte del tablón municipal.

## Captura de evidencia

Ejecución pública de solo lectura el **2026-12-06** mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` establecido en `evidence/`:

- Resultado: `status=ok`, **29** avisos, **2** clics de paginación, `truncated=false`, `complete=true`.
- Páginas y peticiones: página inicial `https://vegadeespinareda.sedelectronica.es/board/` y dos respuestas AJAX consecutivas de «Más publicaciones»; se leyeron las 29 filas deduplicadas.
- Fechas de publicación acreditadas por la sede: **2024-10-11** a **2026-12-04**; las 29 filas contienen fecha de publicación. La fuente no proporcionó fecha de fin para ninguna fila.
- Las 29 filas conservan título, URL de previsualización, expediente, procedimiento, categoría original y descripción. Categorías: Ayudas y Subvenciones (13), Anuncios (12), Empleo Público (1), Presupuesto (1), Urbanismo (1) y Bandos (1). Todos los avisos quedaron con `clase: pendiente`.
- Los enlaces de documento son páginas oficiales `preview-document` de Gestiona; el lector compartido no expone enlaces de adjuntos separados en las filas del tablón.
- Evidencia capturada: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

El test determinista comprueba la lectura paginada y conserva un aviso de categoría general «Anuncios», ajeno a urbanismo.

## Planeamiento y licencias

No se verificó un feed municipal fiable de proyectos de planeamiento ni un registro público fiable de licencias concedidas. Por ello `proyectos.enabled: false` y `licencias.enabled: false`; no se generaron expedientes ni geometrías. La Junta de Castilla y León ofrece su Archivo de Planeamiento Urbanístico y Ordenación del Territorio (https://servicios.jcyl.es/PlanPublica/default_plau.do), recurso útil para consultar instrumentos urbanísticos, pero es un archivo regional de planeamiento y no un feed municipal de expedientes/proyectos que pueda capturarse como salida municipal ordinaria.

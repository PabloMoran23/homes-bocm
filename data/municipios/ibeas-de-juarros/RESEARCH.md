# Ibeas de Juarros: fuentes y captura

## Tablón municipal

- Fuente oficial: [Sede Electrónica de Ibeas de Juarros](https://ibeasdejuarros.sedelectronica.es/info.0), que enlaza el tablón de la sede.
- Tablón leído: [https://ibeasdejuarros.sedelectronica.es/board/](https://ibeasdejuarros.sedelectronica.es/board/).
- Captura en `2026-12-06` mediante `municipio.anuncios_runner.update` y el lector compartido Gestiona. HTTP 200; una página consultada, 0 clics AJAX, 3 avisos, 3 IDs únicos; `truncated=false` y `complete=true`.
- La página no presenta botón de más resultados ni enlace a archivo histórico. No se halló un archivo dedicado del tablón en la sede.
- Todos los tres avisos visibles se conservaron sin filtrar y quedaron `pendiente` de clasificación: expediente `349/2026`, publicado `2026-11-18`; expediente `161/2025`, publicado `2026-08-13`; expediente `162/2025`, publicado `2026-08-13`. La sede muestra categoría `Anuncios` en los tres; procedimientos: `Juzgado de Paz` y `Selecciones de Personal y Provisiones de Puestos` (dos). Cada fila también aporta título y descripción. Los registros llevan URL de vista previa del documento. No hay fechas de fin expuestas en la tabla.
- Evidencia de la lectura del pipeline: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Copia HTML de la primera página: `evidence/board-first-page.html`.

## Otras fuentes oficiales revisadas

- La [web municipal, sección Sede Electrónica](https://ibeasdejuarros.es/sede-electronica/) enlaza la sede, el [Boletín Oficial de la Provincia de Burgos](https://bopbur.burgos.es/) y el Archivo de Planeamiento Urbanístico de Castilla y León. El BOP es un boletín provincial general, sin archivo dedicado exclusivamente a publicaciones de Ibeas; queda fuera del ámbito de captura definido. La sede/tablón municipal es la fuente de anuncios cubierta aquí.
- La web municipal indica que allí se consulta normativa urbanística y mantiene un [directorio general de documentos](https://ibeasdejuarros.es/documents/). Ese directorio no es un tablón municipal ni un listado completo de proyectos.
- La [ficha municipal de la Diputación de Burgos](https://burgos.es/provincia/municipio/ibeas-de-juarros) enlaza el Archivo oficial de Planeamiento Urbanístico de la Junta. La búsqueda accesible consultada en [https://www.jcyl.es/plau/lplanes.plau?municipio=09177](https://www.jcyl.es/plau/lplanes.plau?municipio=09177) respondió con un buscador genérico; la URL final trasladó `municipio=lplanes.plau` y no seleccionó Ibeas. No se pudo verificar un inventario municipal consultable y fiable, así que `proyectos.enabled=false`. El enlace oficial sigue siendo útil para consulta manual.
- El perfil de contratante aparece en la sede y en enlaces municipales, y existe contratación pública externa. No se incorporó: es un servicio separado, no un tablón de anuncios municipal dedicado. La página municipal también enlaza el BOP general; ninguna de estas fuentes es motivo para marcar incompleto el tablón municipal.

## Límites

La captura representa los avisos que el tablón oficial muestra en exposición en el momento de la lectura. No se ofrece archivo histórico en la página, por lo que la captura no acredita anuncios retirados ni constituye una recuperación histórica. El listado estaba accesible y completo según la paginación expuesta; la ausencia de otras categorías en este estado del tablón no se debe a filtros aplicados por el adaptador.

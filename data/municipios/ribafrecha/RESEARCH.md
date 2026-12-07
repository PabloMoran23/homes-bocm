# Ribafrecha: anuncios y cobertura municipal

## Fuentes oficiales comprobadas

- Tablón electrónico oficial Gestiona: <https://ribafrecha.sedelectronica.es/board/>. Respuesta pública HTTP 200; el título de la página es “Sede Electrónica de Ribafrecha - Tablón de anuncios”. El portal municipal enlaza “Tablón de anuncios” a su propia ruta `/board`, que responde 404; el enlace funcional del portal de sede apunta a este tablón Gestiona. No se encontró una segunda réplica municipal independiente.
- Portal municipal: <https://aytoribafrecha.larioja.org/> y su página de Ayuntamiento: <https://aytoribafrecha.larioja.org/ayuntamiento/ayto>. Se comprobó también <https://aytoribafrecha.larioja.org/board>, que devuelve 404. No se halló un listado municipal alternativo de edictos ni un inventario fiable de planeamiento.

La captura usa el lector compartido Gestiona mediante el adaptador municipal. Este obtiene todas las filas visibles, conserva las categorías y procedimientos originales y visita cada página pública de vista previa para incluir el enlace “Descargar una copia” cuando aparece. No se consulta el BOP general de La Rioja ni un servicio independiente de contratación: son feeds separados, no espejos dedicados del tablón municipal.

## Captura en vivo

Ejecución el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`. Estado: `ok`, 3 registros, 0 clics de paginación, `truncated=false` y `complete=true`. Se visitaron el listado y las tres vistas previas siguientes:

| Fecha publicada | Título | Expediente | Procedimiento | Categoría | Descripción |
| --- | --- | --- | --- | --- | --- |
| 2026-12-02 | BANDO RECAUDACIÓN VOLUNTARIA DE IMPUESTOS MUNICIPALES. | 206/2026 | Gestión de Archivo y Documentación | Anuncios | ANUNCIO COBRO DE TRIBUTOS |
| 2026-11-11 | 124-RIBAFRECHA | 18/2026 | Procedimiento Genérico | Anuncios | INFORMACIÓN SOBRE EL NÚMERO DE ELECTORES NACIONALES RESIDENTES EN EL MUNICIPIO. |
| 2026-04-17 | ANUNCIO BOR INSTRUCCION | 214/2022 | Procedimiento Genérico | Anuncios | HORARIO DE ATENCIÓN AL PÚBLICO. |

Las fechas son las que la sede expone como fecha de publicación. La tabla no expone fechas de fin. Cada registro tiene un ID Gestiona estable, UUID de documento y URL HTTPS de vista previa; las tres vistas previas ofrecieron el enlace de descarga. No se observaron campos de adjunto separados en las filas del tablón.

La respuesta del listado verificó un conjunto de tres avisos y no contenía control “Mostrar más”; por ello no hubo páginas adicionales que recorrer en esta lectura. Los tres avisos, incluidos los no urbanísticos, quedan `pendiente` para clasificación posterior.

## Planeamiento, licencias y límites

No se verificó un feed municipal fiable de proyectos/planeamiento ni un registro público fiable de licencias. Se deja `proyectos.enabled=false`, `licencias.enabled=false` y `schedule.enabled=false`; la cobertura del tablón sigue activa e independiente. Si posteriormente aparece un inventario municipal oficial de planeamiento se habilitará como salida de proyectos aparte, sin sustituir ni filtrar anuncios.

No se detectó una denegación de acceso ni fallos de páginas en la captura en vivo. La disponibilidad completa solo se afirma para el tablón público ofrecido por la sede durante esta lectura; los avisos ya retirados del tablón no forman parte del listado vigente.

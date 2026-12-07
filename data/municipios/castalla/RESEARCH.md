# Castalla: fuentes y captura

## Tablón oficial

- Fuente principal: [Tablón electrónico y edictos del Ayuntamiento](https://carpeta.castalla.org/eAdmin/Tablon.do?action=inicioTablon).
- Lista completa expuesta por el propio tablón: [VER TODOS](https://carpeta.castalla.org/eAdmin/Tablon.do?action=verAnuncios). La página afirma que el tablón digital contiene las publicaciones legalmente exigidas, tanto municipales como remitidas por otras administraciones.
- En cada registro la sede proporciona un identificador de documento y un enlace de detalle. La lectura preserva ese identificador y genera un ID estable. La tabla ofrece el periodo de exposición DD/MM/YYYY; ambos extremos se conservan como fecha de publicación/exposición y fecha fin. La sede expone botones de documento mediante JavaScript (`abrir` / `abrirOriginal`), sin href HTTP directo, por lo que no se inventa una URL de descarga.
- La página observada presenta todos sus registros en la lista agrupada, sin paginador accesible. El lector sigue enlaces `rel=next` y controles “Siguiente” si la sede introduce paginación en el futuro. No se halló un archivo histórico separado en la sede; la lista “VER TODOS” incluye también anuncios antiguos que siguen publicados con periodo vigente. No se filtraron registros por materia o fecha.
- No se ha añadido el BOP de Alicante general ni el perfil independiente de contratación: son feeds separados, no tablón municipal ni espejo dedicado del tablón.

## Planeamiento

- Feed municipal verificado: [Modificaciones del planeamiento urbanístico](https://www.castalla.org/servicios/urbanismo/modificaciones-del-planeamiento-urbanistico/), con expedientes y documentos de modificaciones del PGOU en trámite y aprobadas. La adaptación de proyectos produce un inventario de sus títulos y referencia la página fuente. No se infieren fechas ni geometrías. El [Plan General](https://www.castalla.org/servicios/urbanismo/plan-general/) aporta la documentación del PGOU vigente.
- La página municipal de modificaciones es la fuente de proyectos normal del adaptador; `proyectos.enabled=true`. No existe una captura municipal verificada de licencias concedidas en esta investigación, por lo que `licencias.enabled=false`.

## Captura de evidencia (2026-12-07)

Se ejecutó `municipio.anuncios_runner.update` con `manifest._output_dir=evidence/` y el lector público de solo lectura. Resultado: `status=ok`, **382 avisos**, 0 clics/páginas adicionales, `truncated=false` y `complete=true`; 382 IDs únicos. Los 382 registros tienen ambos extremos del periodo en formato ISO. Los campos de categoría, descripción y procedimiento no aparecen en los registros de esta tabla y se dejaron vacíos. Ejemplos no urbanísticos incluidos: reglamento de valoración de servicios sociales, sesiones plenarias, convenios y anuncios de subvenciones. La evidencia JSONL y el estado están en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Límites conocidos

El portal deja el contenido de los documentos tras acciones JavaScript con tokens opacos; el enlace estable de detalle sí queda capturado, pero el fichero no se descargó ni se fabricó un endpoint. Los anuncios que hayan caducado y hayan sido retirados del índice público no se pueden reconstruir desde el tablón actual. No se encontró una página oficial de archivo independiente. Los datos pueden cambiar entre ejecuciones.

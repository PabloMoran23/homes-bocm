# Ahigal — INE 10006

Investigación de fuentes y captura en vivo: 6 de diciembre de 2026.

## Fuentes y cobertura

- Tablón oficial municipal: [Sede Electrónica de Ahigal](https://aytoahigal.sedelectronica.es/) y [tablón de anuncios](https://aytoahigal.sedelectronica.es/board/). Es una sede Gestiona. `portal.adapter` apunta a `municipio.adapters.ahigal:AhigalAyuntamientoAdapter`; `anuncios.enabled` está activado y el lector compartido Gestiona conserva las categorías y procedimientos originales. No se aplican filtros de materia ni fechas.
- La sede muestra «Más publicaciones», que carga el resto del tablón mediante peticiones AJAX con sesión. La lectura real visitó la página inicial y siguió dos cargas adicionales hasta que el lector comprobó el final: **44 avisos, 2 clics, `truncated=false`**. No se observó un enlace separado de archivo histórico; el propio listado devuelto contiene avisos desde 2010.
- Se identificaron los datos de publicación, título, categoría, procedimiento, expediente, descripción y enlace de documento cuando estaban presentes. En esta captura, los 44 registros tienen fecha de publicación documentada entre **2010-07-20 y 2026-12-04**. Las categorías originales fueron: Ordenanzas y reglamentos (27), Ayudas y Subvenciones (7), Órganos de gobierno (3), Presupuesto (3), Anuncios (2) y Urbanismo (2). Las 44 filas conservan expediente, procedimiento, descripción y categoría; la URL apunta al documento en la sede.
- Evidencia estructurada de la lectura real: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. El estado indica 44 filas y lectura completa. Se marcaron como `pendiente` para clasificación posterior.

## Otras fuentes oficiales localizadas

- [Ahigal Informa en Bandomóvil](https://www.bandomovil.com/web.php?municipio=ahigal&pag=1) ofrece un archivo paginado de comunicaciones municipales (avisos cotidianos, deporte, información general y algunos anuncios de empleo). Es un canal informativo útil, pero no se presenta como el tablón legal de la sede ni como réplica dedicada de sus expedientes; se deja como enlace de contexto y no se suma al tablón oficial.
- El [BOP de Cáceres](https://bop.dip-caceres.es/bop/busqueda.html) publica anuncios de distintos organismos y permite buscar por entidad; el [DOE](https://doe.juntaex.es/) también contiene publicaciones de Ahigal. Son boletines generales, no un tablón municipal ni un archivo de ediciones dedicado a Ahigal, así que quedan fuera de esta captura según el alcance. Sus publicaciones no se consideran una falta de cobertura del tablón municipal. El [perfil de contratante](https://aytoahigal.sedelectronica.es/) es otra vía útil para contratación, pero el servicio de contratación independiente no forma parte del tablón.

## Proyectos, licencias y semántica

La sede agrupa procedimientos administrativos y publica avisos individuales de urbanismo, pero no se verificó un inventario separado y completo que funcione como feed municipal de planeamiento. Por ello `proyectos.enabled=false`; las publicaciones urbanísticas del tablón sí quedan incluidas en anuncios. `licencias.enabled=false` porque no se encontró un registro fiable de licencias concedidas. `schedule.enabled=false` y `geocode.jitter_missing=false`. No se inventan fechas ni coordenadas.

## Validación

- Parser y paginación deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_ahigal` — 2 tests correctos. Incluyen un aviso no urbanístico con metadatos de fuente y la unión de filas de dos páginas.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status=ok`, 44 filas, dos cargas AJAX, `truncated=false`, estado completo.

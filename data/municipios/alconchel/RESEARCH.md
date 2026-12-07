# Alconchel

## Anuncios

- Fuente principal: [Tablón de anuncios de la Sede Electrónica de Alconchel](https://alconchel.sedelectronica.es/board/), servido por esPublico Gestiona. El manifest usa el lector compartido y captura todas las categorías expuestas.
- Página de presentación y enlace del tablón: [Sede Electrónica de Alconchel](https://alconchel.sedelectronica.es/info.0).
- La captura local del 2026-12-06 visitó `https://alconchel.sedelectronica.es/board/` y no necesitó llamadas «Mostrar más»: 13 anuncios, `clicks=0`, `truncated=false`. No se detectaron fallos ni límites. El tablón ya expone registros de 2013 a 2026.
- Metadatos de los 13 registros: títulos, URL de previsualización, identificador Gestiona, expediente, procedimiento y categoría originales, descripción y fecha de publicación estaban disponibles en el tablón. No expuso fecha de fin ni enlaces de adjuntos en las filas. Las fechas publicadas abarcan 2013-06-27 a 2026-12-02. Categorías: Anuncios (8), Empleo Público (1), Ordenanzas y reglamentos (2), Órganos de gobierno (2). Procedimientos: ANUNCIOS TABLON, Otros, Procedimiento Genérico, Selecciones de Personal y Provisiones de Puestos y Subvenciones Solicitadas a Otra Administración.
- La web municipal publica además noticias y avisos en categorías como [Bandos](https://ayuntamientodealconchel.es/blog/category/bandos/), [Anuncios](https://ayuntamientodealconchel.es/blog/category/anuncios/) y [Empleo](https://ayuntamientodealconchel.es/blog/category/empleo/), con contenidos adjuntos en algunos artículos. Se documentan como accesos complementarios: no son el tablón ni un archivo oficial completo equivalente y la captura principal no agrega publicaciones de esas categorías.
- El BOP de Badajoz y las plataformas provinciales de contratación son servicios generales ajenos a la captura municipal; el tablón enlazado desde la sede es la fuente municipal de anuncios. El DOE puede publicar anuncios municipales de planeamiento, pero no se identificó un archivo municipal dedicado alojado allí.

## Planeamiento / proyectos

- Fuente oficial verificada: [seguimiento de planeamiento SITEX](https://sitex.juntaex.es/SITEX/planeamiento), Junta de Extremadura. La consulta pública obtiene el municipio Alconchel (identificador interno 8) y su árbol de resultados desde `https://sitex.juntaex.es/SITEX/ptofiguras/listadoresultadossigcat`.
- La captura visitó la página del seguimiento y la lista municipal de resultados; el listado devolvió 20 registros. Estados originales: 11 vigentes, 6 no vigentes y 3 en tramitación. Trece registros tienen fecha de publicación definitiva en el título de la fuente; las restantes fechas quedan vacías.
- Ejemplos verificados: [Modificaciones nº 1 y 2 de las Normas Subsidiarias de Alconchel](https://sitex.juntaex.es/SITEX/ptofiguras/imprimirinfogeneral/34831), vigente, aprobación definitiva 1997-10-29 y publicación definitiva DOE 1998-05-09; [Plan General Municipal](https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/37381), en tramitación; y [Estudio de detalle de calle Primero de Mayo](https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/41216), en tramitación.
- `proyectos.enabled=true` conserva todos los registros expuestos por el inventario oficial, incluidos históricos y expedientes en tramitación. No se asignan coordenadas ni geometría: no se expusieron en el listado consultado.
- La autoridad no ofrece en la fuente consultada un registro público y verificable de licencias concedidas; `licencias.enabled=false`. `schedule.enabled=false` porque no se ha verificado un feed municipal de obras programadas.

## Captura de prueba

La captura reproducible se escribe en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` mediante `municipio.anuncios_runner.update`, con `_output_dir` apuntando a `evidence/`. Estado observado: 13 filas, tablón completo, 0 clics de paginación. Los proyectos se capturaron en `evidence/proyectos.jsonl` (20 filas). `python -m unittest municipio.test_alconchel` ejecuta 3 pruebas satisfactorias, incluida una prueba de paginación Gestiona simulada.

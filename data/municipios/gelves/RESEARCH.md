# Gelves: fuentes y cobertura

## Tablón municipal

La sede oficial enlaza su «Tablón de anuncios» al [Tablón Electrónico de Edictos de Gelves](https://sede.ayuntamientodegelves.es/tablon-1.0/do/entradaPublica?ine=41044). Es un tablón municipal dedicado, servido por la sede del Ayuntamiento. Su listado público no filtra por asunto: conserva las columnas de asunto original, extracto/título, origen, fecha, caducidad y referencia, además del enlace al edicto PDF. La categoría original que muestra actualmente para los registros es `BANDO`; el campo `Origen` se conserva aparte como departamento municipal. Los documentos se capturan pendientes de clasificación.

El listado expone paginación numerada y parámetros de búsqueda por intervalo de fechas; no muestra una pestaña ni URL separada de archivo histórico. La primera lectura indicó 15 registros en 2 páginas. Como comprobación de alcance, se consultó el formulario público con un intervalo amplio anterior a 2026: devolvió el registro 908, que ya aparece en el listado completo actual; no se expuso otra colección histórica. No se encontró una réplica municipal en Diputación. La sede también enlaza el [BOP de Sevilla](https://bopsevilla.dipusevilla.es/) y la [Contratación Electrónica de la Diputación](https://sedeelectronicadipusevilla.es/), fuentes separadas que no forman parte del tablón municipal.

### Captura en vivo

El 2026-12-07 se ejecutó `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. El lector recorrió las páginas 1 y 2, capturó los 15 registros reportados por el tablón y devolvió `truncated: false`; `evidence/anuncios_state.json` confirma `complete: true` y `clicks: 2`.

- Fechas de publicación expresas: 15/15, desde `2024-12-26` hasta `2026-11-26`.
- Fechas de caducidad expresas: 15/15.
- Categoría original: `BANDO` en 15/15.
- Origen/departamento: Secretaría (9), Servicios Sociales (3) y Urbanismo (3).
- Cada aviso conserva su referencia municipal estable, título, URL del tablón, PDF oficial, fecha de publicación y caducidad, categoría, origen y enlace adjunto. La vista no ofreció expediente, descripción separada ni procedimiento por registro.
- La captura incluye materias distintas, entre ellas ayudas y servicios sociales, empleo público, ordenanzas, anuncios y actuaciones urbanísticas. No se aplicaron filtros de materia, categoría ni fecha.

## Planeamiento y proyectos

Se verificaron dos inventarios oficiales de documentación urbanística:

- [PGOU de Gelves](https://www.gelves.es/es/ayuntamiento/pgou/): inventario del plan municipal vigente con 6 documentos de memoria y 20 planos (26 archivos en la captura).
- [Documentos del PGOM](https://gelves.nuevoplan.es/documentos/): sitio dedicado al proceso municipal de revisión del planeamiento, que indica fase 3 y publica 7 PDF (2 archivos de fase 1 y 5 de fase 3).

El adaptador mantiene un registro de proyecto para cada plan y conserva los enlaces documentales. No se atribuyen fechas a los documentos por inferencia de sus nombres/rutas y las fuentes consultadas no aportan geometría verificable asociada. Esta cobertura de planeamiento queda separada de los anuncios del tablón. No se verificó un registro público de licencias concedidas; licencias y calendario quedan desactivados.

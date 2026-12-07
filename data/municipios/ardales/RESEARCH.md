# Ardales — INE 29018

Verificado en vivo el 6 de diciembre de 2026.

## Fuentes oficiales y alcance

- [Tablón municipal de anuncios](https://sede.malaga.es/ardales/tablon-de-anuncios/), dentro de la [sede electrónica oficial del Ayuntamiento de Ardales](https://sede.malaga.es/ardales/), alojada por la Diputación Provincial de Málaga. HTTP 200. Se consultó el listado completo y el endpoint público de documentos asociados a cada publicación.
- [Boletines oficiales](https://sede.malaga.es/ardales/boletines-oficiales/) es una página de enlaces al BOP de Málaga, boletines provinciales y autonómicos, BOE y DOUE. No es un boletín municipal ni un archivo dedicado de Ardales. Se menciona como acceso útil, pero esos feeds generales quedan fuera de esta captura.
- El índice de sede enlaza además al [Portal de Transparencia de Ardales en la Diputación](https://www.malaga.es/gobiernoabierto/entidad/ent-744/ardales), de carácter informativo. No se verificó allí un tablón municipal paralelo ni un inventario fiable de expedientes de planeamiento.

## Captura de anuncios

El tablón devuelve en una sola página cuatro publicaciones, sin enlaces de paginación ni un archivo histórico expuesto. El adaptador sigue enlaces `rel=next`/«Siguiente» si la sede los ofrece en el futuro, evita ciclos y marca la captura incompleta si falla una página o la consulta pública de documentos. En la lectura del 2026-12-06 se visitó una página (0 páginas adicionales), se identificaron cuatro anuncios y cuatro adjuntos. Estado del runner: `status=ok`, `complete=true`, `truncated=false`.

Fechas publicadas por el tablón: 2026-12-01, 2026-11-12, 2026-11-05 y 2024-12-30. Los registros incluyen el identificador de publicación del formulario, título, fecha, unidad tramitadora y descripción. No se muestran campos de expediente ni categoría. Los nombres de los documentos asociados son EDICTO (tres publicaciones) y SORTEO_BIENAL_CANDIDATOS_JURADO (una). La sede entrega el listado de documentos como JSON mediante `obtener_docs.php` y requiere un POST con token de sesión para descargarlos; por ello se conserva el endpoint oficial de consulta junto al identificador de documento y nombre, sin inventar enlaces de descarga estáticos.

Se captura todo el contenido publicado, incluyendo edictos tributarios, inmatriculaciones y el sorteo de jurado, sin filtro temático o cronológico. No se encontró archivo público del tablón en la sede revisada; por tanto, el alcance es la lista viva expuesta y no un histórico de anuncios retirados. La sede tiene también un directorio de boletines generales y un enlace a perfil del contratante/PLACE, pero no son un espejo municipal del tablón y no se incorporan como fuentes de anuncios.

## Planeamiento y otros flujos

No se verificó una fuente municipal fiable de proyectos de planeamiento publicables como actuaciones concretas. `proyectos.enabled` queda en `false` hasta hallar un feed/inventario de expedientes. `licencias.enabled` también queda en `false`: no se identificó un registro público de licencias concedidas. No se inventan coordenadas ni geometrías. `schedule.enabled=false` y `geocode.jitter_missing=false`.

## Implementación y validación

- `municipio.adapters.ardales:ArdalesAyuntamientoAdapter` implementa el contrato `BoardResult`, conserva identidad estable basada en el ID publicado y devuelve todos los avisos deduplicados.
- `python -m unittest municipio.test_ardales` con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`: 2 pruebas correctas. Cubren un aviso no urbanístico, fechas ISO y recorrido/deduplicación de páginas.
- Captura real con `municipio.anuncios_runner.update` y `manifest._output_dir` apuntando a `evidence/`: 4 anuncios, 0 clics de paginación, 4 documentos relacionados y estado completo. Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

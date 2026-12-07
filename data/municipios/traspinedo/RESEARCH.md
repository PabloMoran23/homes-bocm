# Traspinedo: fuentes y cobertura

## Tablón municipal

- Fuente oficial consultada: [tablón de anuncios de la sede electrónica](https://traspinedo.sedelectronica.es/board/).
- Plataforma: Gestiona (`traspinedo.sedelectronica.es`). Se configuró el lector compartido `municipio.gestiona_board.read_board`; el manifest fija `anuncios.enabled: true` y la URL oficial del tablón.
- Lectura en vivo: 6 de diciembre de 2026. Se visitó una página del tablón; la respuesta contiene cinco filas y no ofrece el control «Mostrar más». El lector registró `clicks: 0`, `truncated: false` y `complete: true`.
- Captura local: [anuncios.jsonl](../../../evidence/anuncios.jsonl) y [anuncios_state.json](../../../evidence/anuncios_state.json), generados mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. Los cinco anuncios quedan `pendiente` para clasificación posterior.
- Los cinco registros muestran fecha de publicación `2023-05-24`, categoría original `Ordenanzas y reglamentos`, título, expediente, procedimiento, descripción e URL de vista del documento. La fuente no muestra fecha de fin. Los expedientes y procedimientos capturados son: `361/2022` (Disposiciones Normativas), `329/2022` (Aprobación o Modificación de Ordenanza Fiscal Reguladora), `249/2022` (Aprobación o Modificación de Ordenanza Fiscal Reguladora), `163/2023` (Concesión de Subvenciones) y `304/2022` (Disposiciones Normativas).
- La lista incluye todas las filas visibles sin filtrar por materia. No hay más páginas ni archivo histórico enlazado desde el tablón consultado. La captura refleja el contenido que la sede sirve actualmente; no se infieren publicaciones históricas ausentes.

## Otras fuentes oficiales revisadas

- [Portal de transparencia de la sede](https://traspinedo.sedelectronica.es/transparency): muestra carpetas documentales, incluida «7. URBANISMO, OBRAS PÚBLICAS Y MEDIO AMBIENTE» (215 documentos). Es un repositorio de transparencia, no un tablón o boletín de anuncios; la carpeta se carga mediante Wicket y la consulta pública de su contenido no devolvió una lista de documentos utilizable en esta revisión. No se encontró allí un feed verificable de instrumentos de planeamiento ni expedientes publicados como proyectos.
- La portada oficial anuncia además trámites de urbanismo, pero son trámites administrativos, no un inventario de publicaciones o proyectos. Por falta de un feed fiable, `proyectos.enabled: false`; no se generan proyectos ficticios ni fechas o geometrías inferidas.
- La [web municipal de Traspinedo Informa en Bandomovil](https://www.bandomovil.com/web.php?municipio=traspinedo) ofrece un archivo de comunicaciones municipales. Se conserva como enlace útil, pero no se identificó como tablón administrativo ni boletín oficial municipal, por lo que no se combina con el tablón oficial.
- El [Boletín Oficial de la Provincia de Valladolid](https://bop.sede.diputaciondevalladolid.es/) publica anuncios provinciales que pueden mencionar Traspinedo. Es el boletín general de la provincia, no un archivo dedicado exclusivamente al municipio, y queda fuera de esta captura según el alcance. El perfil independiente de contratación también queda fuera; no se usa como sustituto del tablón.
- No se encontró una réplica del tablón municipal alojada por la Diputación ni otro archivo municipal oficial dedicado adicional.

## Configuración y validación

- Identidad: código INE `47173`, provincia Valladolid, comunidad autónoma `castilla-leon`.
- `licencias.enabled: false`: no se verificó un registro público fiable de licencias concedidas.
- `schedule.enabled: false`; `geocode.jitter_missing: false`.
- Adaptador registrado como `municipio.adapters.traspinedo:TraspinedoAyuntamientoAdapter`. El tablón Gestiona usa el lector compartido, según la guía del proyecto.
- Tests deterministas ejecutados con el Python del lote: `python -m unittest municipio.test_traspinedo` — 2 tests correctos. Cubren la conservación de un aviso de empleo no urbanístico y la lectura de dos páginas paginadas del lector compartido.
- Captura en vivo ejecutada con el mismo Python: `municipio.anuncios_runner.update(manifest)` — `status: ok`, cinco filas, cero clics de paginación, `truncated: false`.

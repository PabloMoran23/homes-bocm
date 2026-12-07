# Frailes — captura municipal (INE 23033)

## Fuentes revisadas

- [Tablón oficial de la Sede Electrónica de Frailes](https://frailes.sedelectronica.es/board/) — sede Gestiona, alojada en `frailes.sedelectronica.es`. El portal de [inicio](https://frailes.sedelectronica.es/info.0) también muestra el bloque «Tablón de anuncios». Captura anónima HTTP en 2026-12-06: 15 avisos en 2 páginas (primera carga y un «Mostrar más» AJAX); el lector terminó sin truncar. El board expone los anuncios vigentes, no un enlace a páginas históricas.
- [Documentos de relevancia jurídica del portal municipal](https://www.frailes.es/documentos-relevancia-juridica) — listado municipal paginado con ordenanzas, documentos de exposición pública y publicaciones de otros asuntos; incluye documentos sobre proyectos de actuación urbanística. Es un archivo documental útil, aunque no se presenta como un tablón o boletín independiente. El acceso directo en esta revisión respondió HTTP 503 (190 bytes); por tanto no fue posible recorrer sus páginas ni verificar una exportación o alternativa oficial de lectura. Esta limitación queda registrada y no se fusionó contenido indexado ni se inventaron filas.
- El portal municipal enlaza el [Perfil del Contratante](https://contrataciondelestado.es/). Es una plataforma de contratación independiente y queda fuera de esta captura. El [BOP de Jaén](https://bop.dipujaen.es/) es el boletín provincial general, también fuera de la captura municipal; el tablero de Frailes ya publica los avisos municipales que incorpora. No se encontró una réplica dedicada del tablón alojada por la Diputación.

## Implementación y resultados

Se configuró el lector compartido Gestiona con `anuncios.enabled: true` y la URL oficial `/board/`. No se filtra por tema, categoría o fecha. Cada fila conserva el ID estable derivado de sede y UUID de documento, el enlace HTTPS de vista previa, título, expediente, procedimiento, categoría, descripción y fecha de publicación documentados por el tablón. Las fechas sin una fecha explícita quedan vacías; las filas capturadas en vivo tenían fecha.

Captura local a `/home/pablo/.local/state/homes-luna-municipios/jobs/frailes/1/workspace/evidence/` mediante `municipio.anuncios_runner.update`:

- 15 anuncios; 1 carga adicional del paginador (2 páginas visitadas); `truncated: false`, `complete: true` para el tablón Gestiona.
- Categorías originales: Ayudas y Subvenciones (5), Empleo Público (3), Presupuesto (3), Anuncios (3), Ordenanzas y reglamentos (1). Esto incluye avisos no urbanísticos.
- 15/15 filas con fecha de publicación, expediente, procedimiento, categoría y descripción; fechas observadas entre 2025-01-03 y 2026-12-04.
- Los nuevos registros conservan `clase: pendiente` para clasificación posterior.
- El archivo de transparencia no pudo agregarse por el HTTP 503; el resultado describe el tablón vigente, no acredita que el archivo documental adicional esté cubierto. Si ese archivo se convierte en un feed accesible de avisos, habrá que incorporarlo con deduplicación y marcar truncamiento ante fallos.

No se verificó un feed municipal confiable y estructurado de planeamiento/proyectos: la página de documentos es un archivo heterogéneo, actualmente inaccesible, sin geometrías ni catálogo estructurado de proyectos. Por ello `proyectos.enabled: false`. `licencias.enabled` y `schedule.enabled` están desactivados, y `geocode.jitter_missing` queda en `false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_frailes` — 2 pruebas pasaron. Comprueban la conservación de un aviso de empleo (no urbanismo) y paginación con deduplicación.

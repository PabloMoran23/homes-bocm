# Humilladero: fuentes y cobertura

## Tablón municipal

- Fuente oficial capturada: [Tablón de anuncios de la Sede electrónica del Ayuntamiento de Humilladero](https://sede.malaga.es/humilladero/tablon-de-anuncios/), alojado en la sede electrónica de la Diputación de Málaga.
- Página de entrada de la sede: https://sede.malaga.es/humilladero/.
- El tablón presenta un listado público mixto, sin selección por categoría. Se conservan todos los registros disponibles, incluyendo empleo, avisos/bandos, tributos/padrones, acuerdos y otras publicaciones.
- La página consultada el 5 de diciembre de 2026 devuelve 21 filas en una sola página. No expone enlaces de página siguiente, archivo público, ni otro control de archivo. El adaptador sigue cualquier enlace explícito “Siguiente” si se incorpora al listado en el futuro; el test cubre dos páginas.
- El lector visitó 1 página (0 clics/páginas adicionales), capturó 21 anuncios y devolvió `truncated=false`. La captura está guardada en `evidence/anuncios.jsonl`; el HTML fuente en `evidence/humilladero_board.html` y el resumen del lector en `evidence/anuncios_state.json`.
- Las 21 filas acreditan fecha y tienen ID de publicación de la sede. Las fechas cubren 2025-05-06 a 2026-11-26. En la lista también constan título, unidad tramitadora y descripción, conservados cuando existen. La página no muestra expediente, categoría formal ni procedimiento separados.
- La acción “Ver” depende de un POST JavaScript a `https://sede.malaga.es/humilladero/obtener_docs.php` con token de sesión que cambia por carga. No hay URL estática de adjunto en la fila. La consulta pública directa a esa acción respondió con “su sesión ha expirado por inactividad”, por lo que no se extrajeron nombres ni enlaces de documentos asociados. No hay un archivo público del tablón enlazado desde la página revisada. Esta limitación afecta a los adjuntos, no a las 21 filas indexadas.

## Planeamiento y otras fuentes

- No se verificó un inventario municipal fiable de planeamiento con anuncios actuales, expedientes y documentos asociados. Por eso `proyectos.enabled=false`; la cobertura de proyectos no está implementada y no se presentan publicaciones del BOP general como si fueran un feed municipal de proyectos.
- La web municipal `https://www.humilladero.es/` respondió HTTP 202 sin contenido en la comprobación directa. No se encontró una fuente oficial alternativa verificable de planeamiento.
- El BOP de Málaga publica avisos individuales del municipio, pero es un boletín provincial general y queda fuera de esta captura. No se ha incluido un servicio independiente de contratación. La sede alojada en Diputación sí se incluye porque es el tablón dedicado al municipio.
- Licencias, agenda y geocodificación faltante permanecen desactivadas según alcance.

## Validación

- Tests deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_humilladero -v` (2 tests OK).
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status=ok`, 21 filas, `truncated=false`.

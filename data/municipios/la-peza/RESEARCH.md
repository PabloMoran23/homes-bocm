# La Peza — INE 18154

## Fuentes verificadas

- Tablón oficial en la sede electrónica Gestiona: https://lapeza.sedelectronica.es/board/ — HTTP 200. Captura pública el 2026-12-06: una página visitada, 9 avisos, 0 clics de paginación, `truncated=false`.
- La sede enlaza desde la portada su propio tablón en `/board/`. Las rutas públicas `/board/archive/` y `/board/archived/` respondieron HTTP 404. `?archive=true` devolvió la misma tabla vigente, no una vista de archivo. No se encontró un archivo histórico expuesto por la sede.
- Portada municipal: https://ayuntamientolapeza.com/ — HTTP 200. Enlaza la sede y una página municipal llamada «Tablón de anuncios»: https://ayuntamientolapeza.com/tablon-de-anuncios/ — HTTP 200. Esa página es un archivo editorial de entradas antiguas del sitio (por ejemplo, programación de fiestas y publicaciones de 2021/2022), no un espejo de los expedientes vigentes en la sede; se conserva como enlace útil, pero no se mezcla con el tablón oficial.
- La Diputación de Granada informó de un Plan Básico de Ordenación Municipal en fase de avance: https://www.dipgra.es/comunicacion/comunicacion-y-prensa/noticias/Darro-y-La-Peza-recibensu-Plan-Basico-de-Ordenacion-Municipal/ . No se encontró un feed municipal fiable de expedientes de planeamiento que permita capturar proyectos; `proyectos.enabled=false`. La noticia de la Diputación no es un registro de proyectos ni se inventa una ficha de planeamiento a partir de ella.

El BOP general de Granada y el servicio de contratación no se incluyen como feeds: no son tablones municipales dedicados. La sede ya publica avisos municipales aunque algunos títulos refieran al BOP.

## Captura y metadatos

`municipio.anuncios_runner.update` ejecutó el lector compartido Gestiona en el directorio de evidencia del trabajo. Se capturaron 9 anuncios, todos con ID de documento Gestiona estable, URL pública de vista previa y, según la tabla, título, expediente, procedimiento, categoría, descripción y fecha de publicación. La categoría publicada fue «Anuncios». Las fechas explícitas recuperadas abarcan 2025-01-21 a 2026-10-30. No se visitaron documentos de vista previa ni se atribuyeron adjuntos no expuestos en el listado.

La captura incluye materias distintas: selección de personal (expedientes 186/2026, 150/2026 y 165/2026), padrón y candidatos a jurado (47/2026 y 51/2024). Las nueve entradas se conservan sin filtro y con clasificación pendiente. Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; el estado informa 9 filas y lectura completa de la lista vigente.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_peza`: 2 tests pasaron; comprueban preservación de un aviso no urbanístico, fechas ISO y lectura de una segunda página simulada.
- Captura en vivo: `municipio.anuncios_runner.update` devolvió `status=ok`, 9 filas, 0 clics y `truncated=false`.
- No se modificaron servicios externos ni se hizo publicación.

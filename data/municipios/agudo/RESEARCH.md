# Agudo — INE 13002

Verificación y captura pública: 2026-12-06.

## Tablón oficial

- [Tablón municipal Gestiona](https://agudo.sedelectronica.es/board/) — fuente oficial de anuncios del Ayuntamiento, consultada mediante el lector compartido `municipio.gestiona_board`. La página respondió y mostró su tabla de anuncios. El lector comprobó el control de paginación «Mostrar más»: no apareció en la respuesta actual, así que no hubo páginas adicionales ni errores intermedios.
- [Sede electrónica de Agudo](https://agudo.sedelectronica.es/) — portada oficial, pero en esta comprobación redirigió repetidamente y no fue una fuente alternativa accesible. El tablón directo sí respondió.
- [Web municipal](https://www.agudo.es/) — aporta noticias y enlaces a normativa, plenos y contratación. No se encontró allí un listado alternativo de anuncios oficiales ni un archivo dedicado del tablón. Sus noticias no se mezclan con el tablón.
- El Boletín Oficial de la Provincia de Ciudad Real publica anuncios municipales, pero es un boletín provincial general, no un espejo dedicado al tablón de Agudo. Se deja fuera del inventario de captura. El perfil de contratante también queda fuera por ser un servicio de contratación separado.

La tabla actual no ofrece una navegación de archivo ni un enlace de publicaciones históricas. La captura cubre todas las filas presentes en el tablón público actual; no acredita anuncios ya retirados del tablón. No se aplicaron filtros por tema, categoría o fecha.

## Captura y metadatos

Ejecución en vivo con `municipio.anuncios_runner.update` y `manifest._output_dir` apuntando a `evidence/`: **5 anuncios**, 0 clics/páginas adicionales, `truncated: false`, `complete: true`. Evidencia conservada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Las fechas de publicación explícitas observadas van de **2026-01-22** a **2026-12-04**. Las cinco filas exponen título, expediente, procedimiento, categoría, descripción, URL de documento y fecha de publicación; no exponen fecha de fin. Las categorías originales incluyen «Anuncios», «Ayudas y Subvenciones» y «Empleo Público». Por ejemplo, se capturaron el anuncio LLEGA700 (148/2025, publicado 2026-12-04), el padrón fiscal de cobranza (109/2026, 2026-11-11), el protocolo municipal (299/2026, 2026-10-06), publicidad de subvención (294/2025, 2026-02-24) y resolución de comisión de selección (5/2026, 2026-01-22). Todos quedan como `pendiente` para clasificación posterior. IDs Gestiona son estables por sede y UUID documental.

La lectura puntual es completa respecto de la lista que el servidor mostró; si el ayuntamiento retira anuncios o la sede deja de exponerlos, esta fuente no presenta un archivo público verificable. No se atribuye cobertura histórica.

## Planeamiento y licencias

La web municipal enlaza normas, actas y documentos, pero no se verificó un inventario o feed fiable de expedientes de planeamiento/proyectos que permita una captura normal reproducible. Se deja `proyectos.enabled: false`. Tampoco se verificó un registro público sistemático de licencias concedidas (`licencias.enabled: false`). No se inventan geometrías ni fechas. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_agudo`: **2 pruebas correctas**. Se prueba una notificación no urbanística con su categoría original y lectura de dos páginas sin filtros. La captura de producción usó el lector Gestiona compartido y devolvió `status: ok`, 5 filas, sin truncamiento.

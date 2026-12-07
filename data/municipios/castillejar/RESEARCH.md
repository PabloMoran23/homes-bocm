# Castilléjar — INE 18045

Verificación en vivo: 2026-12-06. La captura municipal de avisos usa el tablón
oficial Gestiona; la planificación y las licencias quedan desactivadas porque no
se verificó un inventario municipal fiable para esos feeds.

## Avisos municipales

- Tablón oficial: https://castillejar.sedelectronica.es/board/
- Sede electrónica e información de servicios: https://castillejar.sedelectronica.es/info.0
- Boletín Oficial de la Provincia de Granada: https://bop.dipgra.es/ (referencia
  útil; es el boletín provincial general, no un espejo municipal dedicado, por lo
  que no se incorpora al conjunto del tablón).

La sede identifica expresamente «Tablón de anuncios». El lector compartido
`municipio.gestiona_board.read_board` recorrió el listado completo que expuso el
6 de diciembre: **1 página inicial, 0 clics de “Mostrar más”, 2 avisos, sin
truncamiento**. No había enlace a un archivo histórico ni paginador en esa
respuesta. La consulta directa de `info.0` produjo un bucle HTTP 302 en este
entorno; el tablón `/board/` respondió HTTP 200 y fue accesible sin iniciar
sesión. No se encontró una réplica oficial municipal dedicada adicional.

Avisos recogidos (IDs estables Gestiona basados en sede y UUID de documento):

| Fecha publicada | Título | Expediente | Procedimiento | Categoría | Descripción | Documento |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-11-30 | Anuncio de la convocatoria | PLN/2026/8 | Convocatoria de El Pleno | Anuncios | Anuncio Convocatoria Extraordinaria Urgente | https://castillejar.sedelectronica.es/preview-document/b0977d59-376b-4d2a-8d55-f8ef37e82c80 |
| 2026-11-09 | 045-CASTILLÉJAR | 78/2026 | Padrón Municipal de Habitantes | Anuncios | CIFRAS ELECTORES OCTUBRE | https://castillejar.sedelectronica.es/preview-document/7758e754-bfca-40f0-b912-0fe56dc139ce |

Se revisaron las dos páginas públicas de vista previa de documentos enlazadas
desde el tablón. Ambas respondieron HTTP 200 y exponen el documento PDF mediante
un `iframe`; los enlaces de vista previa se guardan en la columna `url` de la
captura. Se conservó la categoría y el procedimiento originales y el pipeline
dejó las clases como `pendiente`. No se dedujeron fechas adicionales.

Cobertura: lectura completa de lo actualmente expuesto en el tablón, no de
anuncios retirados o de un archivo histórico que la sede no ofrece en la página
pública revisada. No se consultaron categorías de forma selectiva. Empleo,
normativa, subvenciones, contratación, planeamiento y cualquier otra materia se
aceptan sin filtros cuando aparecen en el listado.

## Planeamiento y licencias

`proyectos.enabled: false`: no se verificó un feed oficial municipal vivo de
instrumentos/proyectos urbanísticos que pueda alimentar la salida normal de
proyectos. Las fuentes encontradas describen planeamiento histórico o el estado
general del territorio, no un inventario fiable de expedientes de planeamiento
publicados. No se generaron proyectos sintéticos ni geometrías. `licencias` está
desactivado porque la sede ofrece solicitudes de licencia, pero no se verificó
un registro público de licencias concedidas. `schedule.enabled` y
`geocode.jitter_missing` están desactivados.

## Evidencia y validación

La ejecución solicitada de `municipio.anuncios_runner.update` escribió en
`/home/pablo/.local/state/homes-luna-municipios/jobs/castillejar/1/workspace/evidence/`:

- `castillejar-board-source.html`: respuesta fuente del tablón.
- `castillejar-preview-<UUID>.html`: las dos vistas oficiales que muestran los PDF.
- `anuncios.jsonl`: dos avisos, con URLs oficiales, expediente, título,
  procedimiento, categoría, descripción y fecha explícita.
- `anuncios_state.json`: `complete: true`, `rows: 2`, `clicks: 0`.

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
-m unittest municipio.test_castillejar -v`: 2 pruebas correctas. Cubren la
conservación de un aviso no urbanístico y la lectura determinista de varias
páginas, incluidas fechas, categorías y metadatos de origen.

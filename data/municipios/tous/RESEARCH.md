# Tous — INE 46246

Verificación y captura pública: 2026-12-06. La captura de anuncios es una
instantánea del tablón visible en la fecha de consulta; conserva todas las filas
devueltas por la sede, sin filtrar por materia.

## Anuncios oficiales

- Tablón oficial Gestiona: https://ayuntamientotous.sedelectronica.es/board/
- Sede municipal: https://ayuntamientotous.sedelectronica.es/
- El tablón devolvió HTTP 200 y tres anuncios en una página. Se visitó una página,
  se hicieron cero clics de paginación y el lector compartido informó
  `truncated: false`. El marcado no ofrecía control «Mostrar más», paginación ni
  enlace a un archivo histórico del tablón. No se halló un archivo separado de
  anuncios municipales; por ello la captura representa las filas actualmente
  expuestas, no un histórico de publicaciones retiradas.
- Los anuncios conservan ID estable Gestiona, URL oficial del documento, título,
  fecha de publicación documentada, expediente, descripción y los valores de
  categoría/procedimiento publicados por la sede. Las tres filas son:
  ordenanza PPPNT de agua y alcantarillado (2026-11-12, expediente 1302/2026),
  convocatoria de subvenciones para libros (2026-08-21, expediente 1292/2026) y
  listas definitivas de miembros del jurado (2025-01-15, expediente 1325/2024).
  No se inventan fecha de fin ni metadatos ausentes.
- La sede enlaza BOP Valencia, DOGV y perfil del contratante. El BOP provincial
  general y el servicio de contratación son feeds independientes, no tablones
  municipales ni réplicas dedicadas, por lo que no se mezclan en la captura.

## Planeamiento y proyectos

- Archivo municipal de transparencia: https://ayuntamientotous.sedelectronica.es/transparency/
- Carpeta municipal «Planeamiento Urbanístico»:
  https://ayuntamientotous.sedelectronica.es/transparency/06567f10-e508-4ba4-9d2b-ea6b42cb4eb0/
- Registro autonómico de planeamiento enlazado desde esa carpeta:
  https://mediambient.gva.es/auto/urbanismo/reg-planeamiento/4%20VALENCIA/46246%20TOUS/
- La carpeta municipal presenta cuatro grupos de documentos (Normas Subsidiarias
  1989: 13; modificación 1: 7; modificación 2: 7; modificación 3, ampliación del
  cementerio: 3). Es un archivo documental de instrumentos y anexos, no un feed
  enumerado de expedientes de proyectos en tramitación con estado/fechas fiables.
  La página presenta los grupos mediante controles de expansión Wicket, no un
  listado público directo de expedientes actuales. No se verificó un feed
  municipal de proyectos activos, así que `proyectos.enabled` queda en `false`.
  El registro GVA y el archivo de transparencia son enlaces útiles para consulta;
  no se crean proyectos sintéticos a partir de carpetas históricas.
- No se verificó un registro público de licencias concedidas (`licencias.enabled:
  false`). `schedule.enabled` y `geocode.jitter_missing` también quedan en
  `false`; no se fabrican fechas ni coordenadas.

## Evidencia y validación

- `evidence/board-page-001.html` preserva la respuesta original del tablón.
- `evidence/board-capture.json` registra URL solicitada, páginas visitadas,
  recuento y truncamiento; `evidence/anuncios.jsonl` y
  `evidence/anuncios_state.json` son la salida del runner.
- Captura real mediante `municipio.anuncios_runner.update` con
  `manifest._output_dir` apuntando a `evidence/`: `status=ok`, 3 anuncios,
  `clicks=0`, `truncated=false`, todos con `clase=pendiente`.
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_tous`: 2 pruebas correctas. Cubren un aviso de
  empleo (no urbanismo), conservación del catálogo y expediente, conversión de
  fecha, paginación de dos páginas y deduplicación entre páginas.

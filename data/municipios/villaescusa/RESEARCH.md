# Villaescusa — INE 39099

Verified live on 2026-12-07. The official electronic-sede notice board returned
12 notices, including a non-urbanism item, and its “Mostrar más” continuation
completed successfully. The capture is retained in `evidence/anuncios.jsonl`
and `evidence/anuncios_state.json`.

## Official sources checked

- [Municipal electronic sede](https://aytovillaescusa.sedelectronica.es/):
  HTTP 200. Its navigation exposes the explicit [Tablón de anuncios](https://aytovillaescusa.sedelectronica.es/board/)
  and the [transparency portal](https://aytovillaescusa.sedelectronica.es/transparency).
- [Official notice board](https://aytovillaescusa.sedelectronica.es/board/):
  HTTP 200, Gestiona. Read the initial listing and one Wicket “Mostrar más”
  request (2 board requests total); the reader reported 1 continuation click,
  12 unique notices and `truncated: false`. All rows were retained regardless
  of category. The listing exposed title, expediente, procedure, original
  category, description, explicit publication date and a stable public preview
  URL. Dates documented by the records range from 2025-11-28 through
  2026-11-30. Eleven rows were categorized “Anuncios” and one “Urbanismo”.
  No end dates were present. The public preview pages offer the document viewer
  and download controls; the shared reader preserves the preview URL rather than
  separately extracting each download URL.
- [Transparency portal](https://aytovillaescusa.sedelectronica.es/transparency):
  HTTP 200. It presents transparency document groups (including normativa,
  ayudas, urbanismo and empleo público), not another exposed-notice list. It is
  useful for supporting public documents but is not a second notice feed.
- [Municipal website](https://villaescusa.es/): HTTP 200. It has municipal
  news, events, meeting minutes and links to the electronic sede. No separate
  official notice list/archive was linked there. The municipal
  [contracting profile](https://villaescusa.es/perfil-del-contratante/) links to
  Spain's independent procurement platform; that feed is outside this municipal
  board capture.
- The lookalike host `https://villaescusa.sedelectronica.es/board/` serves a
  different Villaescusa and was excluded. The official municipality's Gestiona
  host is `aytovillaescusa.sedelectronica.es`.
- No public archive control appeared on the official board. The guessed
  `https://aytovillaescusa.sedelectronica.es/board/archive/` route returned
  HTTP 404. The capture therefore covers the complete exposed list, not ended
  notices that the board no longer exposes. The general [Boletín Oficial de
  Cantabria](https://boc.cantabria.es/) is not a dedicated municipal board or
  issue archive, so it is not joined to the capture. BOC documents that the
  municipality also posts in its electronic board are represented when they are
  present there.

## Planning and licence coverage

- The municipality identifies the current general plan as the Normas
  Subsidiarias del Arco Sur-Este (1983), with later modifications. The
  Government of Cantabria's [AUCAN planning archive](https://www.territoriodecantabria.es/urbanismo/aucan)
  and [SIUCAN map viewer](https://mapas.cantabria.es/) are useful official
  planning references.
  AUCAN is an archive of planning instruments, not a maintained feed of current
  municipal development projects with record-level dates and geometry. No such
  project feed was verified, so `proyectos.enabled` is false. Urbanism notices
  on the official board remain captured in anuncios.
- No public granted-licence register was verified; `licencias.enabled` is
  false. Schedule ingestion is disabled, and missing coordinates are not
  jittered.

## Validation and capture

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_villaescusa`: 1 test passed. The deterministic test
  verifies an employment notice and the second Wicket page.
- Live `municipio.anuncios_runner.update` with the manifest output directory set
  to this job's `evidence/`: `status: ok`, 12 rows, 1 continuation click,
  `truncated: false`; all 12 are marked pending classification by the shared
  pipeline.
- The evidence state records `complete: true`, `rows: 12` and the official board
  URL. No external site was modified.

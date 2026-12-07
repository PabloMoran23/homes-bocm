# Darro — INE 18063

## Official announcement sources

- [Official Darro e-office home](https://darro.sedelectronica.es/info.0) — Gestiona
  landing page with an announcement-board preview. Its navigation links to the
  official [Tablón de anuncios](https://darro.sedelectronica.es/board/).
- [Official Darro Tablón de anuncios](https://darro.sedelectronica.es/board/) —
  HTTP 200 during the live read on 2026-12-06. This is the municipal board
  configured in the manifest and read by the shared `municipio.gestiona_board`
  reader. The page exposed six rows and no further-page control; one page was
  visited (0 pagination clicks). The run completed with `truncated: false`.
- Each row links to an official Gestiona preview-document URL on
  `darro.sedelectronica.es`; those document URLs are retained in
  `evidence/anuncios.jsonl`. The raw board HTML and capture metadata are saved in
  `evidence/darro-board-page-001.html` and
  `evidence/darro-board-evidence.json`.

## Live result and metadata

The 2026-12-06 capture returned 6 distinct document IDs. Every record has an
official source URL, title, expediente, original procedure, original category,
description and explicit publication date. There are three procedure/category
values in the source rows: `Corporación y Cargos Públicos` / `Anuncios` (1),
`Pagos` / `Anuncios` (4) and `Actuaciones Judiciales` / `Anuncios` (1). The
publication dates range from 2025-01-17 to 2026-11-06. No end dates were shown.
All six records are captured as `pendiente` for subsequent shared-pipeline
classification; none were filtered by subject.

The rows include a council-retribution resolution (2026-11-06), four documents
for the GDR Leader aid publication (2026-05-12), and the definitive jury
candidate list (2025-01-17). These examples demonstrate inclusion across
subjects, not a subject filter. Stable IDs use the shared reader's hash of the
official host and source document UUID.

## Other links and boundaries

The e-office also links to the [municipal transparency portal](https://darro.sedelectronica.es/transparency),
the [regulations section](https://darro.sedelectronica.es/normative), and the
[contractor profile](https://contrataciondelestado.es/wps/poc?uri=deeplink%3AperfilContratante&idBp=FcK5lCx%2BqAumq21uxhbaVQ%3D%3D).
The profile is a separate procurement service; its feed is outside this
municipal announcement-board capture. The general [Granada Provincial Gazette
(BOP)](https://bop.dipgra.es/) is a separate provincial publication stream,
not a dedicated municipal board or Darro issue archive, so it is not merged
into this capture.

Historical material identifies `www.ayuntamientodedarro.com` as a former
municipal site, including a 2018 reference to a “Tablón de Anuncios”. Both HTTP
and HTTPS requests to that hostname failed DNS resolution during this check.
The current official e-office is reachable and links directly to the board;
no former-site archive URL or working public archive was exposed. This leaves
historical material that may have existed on that former site unverified; it
does not affect completeness of the currently exposed Gestiona board.

No dedicated public archive control appeared on the current board page. The
board reader captures every row currently exposed there, not a claim to an
all-time archive of withdrawn notices. No other dedicated official mirror or
municipal issue archive was found in the e-office navigation. The BOP and
contractor profile are noted above for reference, not treated as missing board
feeds.

## Planning, licences and schedule

No reliable public feed of specific planning projects or instruments was found
on the municipal e-office pages reviewed. `proyectos.enabled` is therefore
false. No public municipal licence register was verified, so
`licencias.enabled` is false. `schedule.enabled` and
`geocode.jitter_missing` are false; no coordinates were inferred.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_darro` — 1 test passed. The fixture verifies a
  non-urbanism notice, source fields and ISO dates across two Gestiona pages.
- `municipio.anuncios_runner.update` with the Darro manifest and
  `manifest._output_dir` set to the workspace `evidence/` directory — status
  `ok`, 6 rows, 0 pagination clicks, `truncated: false`.
- No external site was written, and no deployment, GitHub or database operation
  was performed.

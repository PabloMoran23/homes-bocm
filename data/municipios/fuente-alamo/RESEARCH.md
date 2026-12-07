# Fuente-Álamo — INE 02033

Research and live capture: 2026-12-06. Public read-only HTTP requests only.

## Official notice sources

- Main official board: https://fuente-alamo.sedipualba.es/tablondeanuncios/default.aspx
  — Sedipualba, branded for AYUNTAMIENTO DE FUENTE-ÁLAMO (P0203300I). Its current
  list declares four pages and returned 117 records.
- Public archive: https://fuente-alamo.sedipualba.es/tablondeanuncios/default.aspx?pub=false
  — linked from the board as “Obtener certificados de publicación”; it declares
  seven pages and returned 198 records. This is a separate historic list, with no
  overlap with the current list during this capture.
- Official supplemental RSS: https://fuente-alamo.sedipualba.es/tablondeanuncios/tablon_rss.aspx
  — returned 20 notice entries, all already present in the two board lists.
- Detail pages use the official pattern
  https://fuente-alamo.sedipualba.es/tablondeanuncios/anuncio.aspx?id={id};
  attachments use official `documento.aspx` links on the same host.
- Municipal website: https://aytofuentealamo.es/ — links to the electronic seat
  and surfaces selected current notices, but is not a complete board mirror.
  https://aytofuentealamo.es/tablon-de-anuncios/ is an empty WordPress page and
  exposes no separate list or archive in the verified response.

The official current list and archive were read through all 11 pages using the
public ASP.NET viewstate postback (page selector values 0–3 and 0–6). All 315
distinct entries were opened individually to collect detail metadata and
attachments. The RSS was read and unioned by the stable notice ID. There were no
page, detail, or RSS failures, repeated-page loops, or page caps. Capture result:
315 rows, 315 distinct IDs, 11 list pages, `truncated: false`, `complete: true`.
Evidence is in the job-local `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json` files.

## Captured fields and limits

Every entry has the official notice ID, absolute detail URL, title, explicit
publication date, seal date/time, notice code, official detail description and
at least one official attachment URL. 270 entries also document an exposure end
date. Dates were normalized to ISO `YYYY-MM-DD`; no dates were inferred. The
board does not label a source category or procedure in its notice details, so
those fields are not synthesized. Entries remain `clase: pendiente` for the
shared classification pipeline. Capture includes all topics, including
employment, meeting minutes, rules, and other notices.

## Planning and related feeds

The municipal “Normativa Municipal” page,
https://aytofuentealamo.es/normativa-municipal/, lists ordinance documents, not a
current planning-instrument or project inventory. The municipal pages and
publicly verifiable sources reviewed did not establish a reliable planning feed
for this adapter, so `proyectos.enabled` is false. No granted-licence register
was verified; `licencias.enabled` is false. Scheduling is disabled and missing
coordinates are not jittered. No coordinate is emitted.

The municipality also links a Perfil del Contratante and the Plataforma de
Contratación del Sector Público. Those are separate procurement services, not
additional dedicated municipal notice-board lists. The general provincial
gazette is likewise outside this municipal-board capture. The municipal board
itself includes all its public notices without subject or date filtering.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_fuente_alamo`
  — 3 tests passed: non-urbanism notice and explicit metadata, parsing page
  selection, and following a multi-page listing through its public postback.
- Live local capture through `municipio.anuncios_runner.update` with
  `manifest._output_dir` set to the workspace `evidence/`: status `ok`, 315 rows,
  11 listing pages, not truncated.

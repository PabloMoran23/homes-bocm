# Gérgal — INE 04050

Research and live read-only capture: 6 December 2026. All captured notices remain
`pendiente` for classification by the shared pipeline. No subject or date filters
are used.

## Notice sources and observed coverage

- [Official electronic seat board](https://sede.gergal.es/board) — HTTP 200 on the
  live run. One listing page was visited; it contained **5 notices** and exposed
  no next-page control. The board rows link to individual document previews.
- [Seat home page](https://sede.gergal.es/info.0) — links to the board and displays
  recent board notices. The home page is a secondary entry point, not a separate
  notice feed.
- [Municipal categorized notice board](https://www.gergal.es/Servicios/cmsdipro/index.nsf/tablon_view_categoria123.xsp?p=Gergal)
  — dedicated municipal mirror hosted by Diputación de Almería. It exposes
  categories including employment, rules, contracts, grants, plans, territory,
  and others. The current public request returned HTTP 200 with a human-verification
  challenge, so no rows could be read from it.
- [Municipal public archive](https://www.gergal.es/Servicios/cmsdipro/index.nsf/tablonhp_view.xsp?p=Gergal)
  — linked as “Histórico” from the categorized board and exposes year groups
  (2026 back to 2018 in the indexed view). It returned the same human-verification
  challenge. The adapter marks this source gap as `truncated`; no CAPTCHA solving
  or access-control bypass was attempted.

The legacy board is an official municipal mirror, so its failure means this is a
partial capture even though the current seat board is readable. Separate
provincial gazette and procurement feeds are not included: they are not municipal
boards or dedicated municipal notice archives.

## Live capture

`municipio.anuncios_runner.update` ran with `manifest._output_dir` set to the
requested `evidence/` directory. Result: **5 rows**, 0 listing pagination clicks,
`truncated: true` / state `complete: false` because both CMSDIPRO sources were
challenged. Each seat notice has its public preview URL, source title, expediente,
procedure, category, description, publication date, creation date, and PDF preview
and download links where exposed.

The five source publication dates are 2026-12-01 and 2026-11-04 (four notices).
The first notice is a plenary-session call, a non-urbanism notice. All five are
categorized “Órganos de gobierno”; the source procedures are “Convocatoria de El
Pleno” and “Acceso a la Información Pública”. No missing dates are filled from
capture time. Source page snapshots, detail pages, `anuncios.jsonl`,
`anuncios_state.json`, and the live report are preserved under the job's
`evidence/` directory.

## Planning and licences

`proyectos.enabled: false`: the checked official material exposes planning
publications as individual notices but no reliable, separate, complete planning
inventory/feed. The existence of an isolated study-detail notice is not treated
as a project feed. `licencias.enabled: false`: no public register of granted
licences was verified. Schedule ingestion is disabled and missing-coordinate
jitter is disabled; no coordinates are synthesized.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_gergal -v` — 3 tests passed, including a non-urbanism notice, two-page listing traversal/deduplication, and repeated-page truncation.
- Live `anuncios_runner.update` — 5 rows written; incomplete state correctly retained due to inaccessible official mirror/archive.

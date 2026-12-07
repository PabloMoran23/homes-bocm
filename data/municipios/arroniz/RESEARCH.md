# Arróniz municipal-source research

## Notice sources

The capture combines two official municipal notice sources and deduplicates by stable source/document identity:

1. [Ayuntamiento de Arróniz: Tablón de anuncios](https://www.arroniz.org/es/ayuntamiento/tablon-de-anuncios.html) — the municipal site exposes numbered archive pages (`?page=2` through `?page=22`). The first page is the unparameterized URL; `?page=1` repeats it. Each listing links to the municipality's published document and displays a date and title. It does not expose a separate category, procedure, or description in the list.
2. [Arróniz electronic board (Sedipualba)](https://arroniz.sedipualba.es/tablondeanuncios/) — dedicated municipal e-board with current publications, all-announcements archive at [Anuncios publicados](https://arroniz.sedipualba.es/tablondeanuncios/default.aspx?pub=false), and a [public RSS feed](https://arroniz.sedipualba.es/tablondeanuncios/tablon_rss.aspx). The archive uses a public WebForms page selector and exposed three pages in this capture. Public notice detail pages provide the notice code, exposure interval, time-stamp date, and available attachment links. The RSS feed currently exposes only the latest notices, so the adapter uses the board and archive instead of relying on RSS alone.

The Sedipualba list includes notices across its exposed board filters (municipal agreements/resolutions, announcements, calls, edicts, public employment and other notices); no subject or date filters are applied by the adapter. The municipal website archive also contains non-urbanism items such as job offers and public event notices, which are retained.

## Live capture

Captured with `municipio.anuncios_runner.update` on 2026-12-06, with `manifest._output_dir` set to `evidence/`.

- Result: `status=ok`, `truncated=false`, 294 unique pending-classification records.
- Ayuntamiento website: 22 listing pages visited; 216 notices captured.
- Sedipualba: current board plus all 3 public archive pages; 78 distinct notices captured, with 78 public detail pages visited.
- Total: 104 source/list/detail page requests in the reader result; all 294 records have an explicitly displayed date in ISO form, from 2022-02-03 through 2026-12-04. Sedipualba records preserve the exposed-from and end dates; all 78 have the announcement code and attachment links where listed. The website records preserve the document URL as both source and attachment URL.
- Source page HTML is preserved under `evidence/arroniz-*.html`; the resulting capture is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
- No failed pages or known page caps remained in the successful capture. Categories/procedures and descriptive text are not consistently exposed by the public pages; the adapter preserves them when supplied by the detail page and leaves absent fields empty.

The general [Boletín Oficial de Navarra](https://bon.navarra.es/) is a province-wide gazette, not a dedicated Arróniz board or municipal issue archive, so it is outside this municipal capture. Independent procurement feeds are also outside scope. Neither is used to label the municipal board incomplete.

## Planning, licensing, and other coverage

The Government of Navarra provides an official [SIUN planning viewer](https://gissiun.tracasa.es/navegar/iframe.aspx?UNIVERSE=0) and [planning-document downloads](https://www.navarra.es/es/territorio-paisaje-y-urbanismo/descargas), including current municipal instruments. These are useful references for the plan in force, but the reviewed public pages do not expose a stable, machine-readable Arróniz project/publication inventory suitable for the normal project capture. `proyectos.enabled` is therefore false; no project records are inferred from notices or plan documents. `licencias.enabled` and `schedule.enabled` remain false, and missing geocodes are not jittered.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_arroniz` passes. Tests cover a non-urbanism employment notice, ISO dates, municipal archive pagination, and multi-page Sedipualba archive metadata.

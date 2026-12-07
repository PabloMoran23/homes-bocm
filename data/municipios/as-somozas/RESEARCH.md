# As Somozas — As Somozas INE 15081

Research and live capture: 6 December 2026.

## Official notice sources

- Municipal electronic office and notice board: https://assomozas.sedelectronica.gal/board
- Office home page, which repeats the three most recent board notices: https://assomozas.sedelectronica.gal/info.0
- Official municipal website: https://assomozas.es/
- Municipal planning page (links to the Xunta planning register): https://assomozas.es/plan-urbanismo/
- The site links to the independent State Contracting Platform for its contractor profile. That procurement service is outside this municipal-board capture. The general BOP da Coruña is also outside scope; BOP documents individually posted to the municipal board are included as board notices.

The office page explicitly links to “Taboleiro de anuncios.” The board has one listing table with the source fields Documento, Expediente, Procedemento, Categoría, Descrición and Data de Publicación, plus official `preview-document` URLs. The board search form searches the active listing; no historical archive link or date archive, pagination control, or additional municipal board list was exposed on the board or office home page. The current HTML contained eight notices and no next-page control. The home page's three notice snippets were present in that same board listing, so they were not treated as a separate feed. The reader uses the shared Wicket/Gestiona board parser at the configured official board URL; the live board's HTML fields and UUID document previews match that reader's record contract.

## Capture

Live read via `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/`:

- Status `ok`; 8 records, 0 pagination clicks, `truncated: false`, `complete: true`.
- Pages visited: `https://assomozas.sedelectronica.gal/board` (one page); the reader opened no additional pages because no pager was exposed.
- Observed explicit publication-date range: 2026-01-02 through 2026-12-01. All 8 rows gave a publication date, title, expediente, procedure, category, description, and UUID-backed official preview URL. The original source category and procedure were retained. No end dates were supplied in the listing.
- Examples include public-information notices, a municipal tax notice, a contracting delegation, a vegetation-management notice, a birth subsidy notice, and the 2026 budget. No category or subject filters were applied.
- Captured files: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The board read was complete for the public active listing returned by the source. It does not expose a public archive in the pages checked, so this capture does not claim historical notices that are no longer listed. No separate general provincial gazette or independent procurement feed was added.

## Planning and other feeds

The municipality's Plan Urbanismo page links to the Xunta de Galicia's official SIOTUGA inventory at https://siotuga.xunta.gal/siotuga/inventario.php. Its public JSON endpoints return the municipal general-plan inventory and the document detail. The current inventory returned the adopted “PLAN XERAL DE ORDENACIÓN MUNICIPAL” (SIOTUGA id 22537), with approval date 2006-03-13, BOP date 2006-04-07, and DOG date 2006-04-03. The adapter captures this verified planning record and its listed source documents to the normal projects output. No geometry or execution schedule is supplied. `proyectos.enabled` remains true; `schedule.enabled`, `licencias.enabled`, and missing-coordinate jitter are disabled.

The municipal planning page also links to https://inventario.assomozas.es/ for roads, water supply, and sanitation inventories. That is a public-assets inventory rather than a planning-notice feed. The town website has general news and a contractor-profile link, but no additional notice-board archive or separate municipal gazette was identified. The municipal site links to the general Xunta/SIOTUGA and the municipal board; the latter is the source for notices.

## Tests and evidence

Run with the required environment:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_as_somozas
```

All 3 tests pass. They cover SIOTUGA dates/documents, capture of a non-urbanism employment notice, and shared-reader pagination over a two-page fixture. A live planning capture also returned one SIOTUGA record and wrote `evidence/proyectos.jsonl`.

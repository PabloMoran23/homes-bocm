# Antella (46040): official notice board research

## Official sources checked

- [Municipal electronic office](https://antella.sede.dival.es/), identified as the AJUNTAMENT D'ANTELLA office in the site footer and legal notice.
- [Anuncios publicados board](https://antella.sede.dival.es/tablondeanuncios/default.aspx), linked from the home page as “Tablón de Anuncios Electrónico”. This is the dedicated municipal board, hosted by Sedipualb@ / Diputació de València.
- [Board RSS feed](https://antella.sede.dival.es/tablondeanuncios/tablon_rss.aspx), linked from the board. It exposed a recent-news feed; the board listing is the primary list and had 26 notices at capture.
- [Publication certificate view](https://antella.sede.dival.es/tablondeanuncios/default.aspx?pub=false) is linked from the board. This is a certificate function, not a separate searchable historical archive.

The home page links directly to the municipal board. The board table exposes the currently published notices and their publication/exposure date ranges. Each row opens an official detail page, which may expose one or more `documento.aspx` attachments. The capture follows every row in the complete listing and each linked detail page. The inspected listing exposed all 26 rows in one page; it did not offer a next-page link. The adapter follows a same-host next-page link if the platform exposes one and marks the result truncated on loops, detail failures, or list failures. There was no separate public archive of withdrawn notices exposed in the board UI during this inspection. The RSS is not treated as a full archive.

## Live capture

Ran `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/`.

- Result: `status=ok`, 26 notices, 0 additional listing pages, `truncated=false`.
- Detail pages visited: 26. All succeeded; no access denial or failed page was observed.
- Linked attachment documents exposed: 31.
- Publication dates explicitly displayed in the list: all 26, from `2021-12-20` through `2026-12-01`.
- Exposure end dates explicitly displayed: 20 of 26. The other six rows did not display a valid end date.
- Notice IDs are the stable Sedipualb@ numeric document IDs, prefixed with the municipal source identity (`antella-sedipualba-`). The record retains the official detail URL, source date text, available attachments, and notice panel text.
- The board did not expose a distinct category or procedure field in its rows or detail pages inspected. Those fields are therefore not inferred. Captures remain pending classification in the shared pipeline.
- The notices cover every published subject in the board listing, including non-urbanism announcements such as school enrolment, public employment/procedure announcements, municipal finance, subsidies, rules, and planning matters.

The general [Butlletí Oficial de la Província de València](https://bop.dival.es/) and the independent [Public Sector Procurement Platform](https://contrataciondelestado.es/) are useful official links but are not part of this capture. No dedicated Antella archive on either service was verified. The municipal board is not considered incomplete for omitting those separate feeds.

## Projects and other outputs

Official sources surfaced planning-related notices, including a municipal plan detail, but no reliable, dedicated municipal planning-project inventory/feed was verified for normal project output. DOGV/RPUC references to planning acts are publications/registries rather than a verified feed of Antella project records for this adapter. Planning notices remain included in the all-subject announcement capture. Accordingly, `proyectos.enabled=false`. No public licence register was verified (`licencias.enabled=false`). Scheduling is disabled and missing geometry is not jittered.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_antella` passes (2 tests), including a non-urbanism notice and a multi-page listing fixture with deduplication.

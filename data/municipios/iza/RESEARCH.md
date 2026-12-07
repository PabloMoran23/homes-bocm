# Iza / Itza (31131): capture research

## Official sources checked

- Municipal website: https://www.municipiodeiza.es/ and its Tablón page https://www.municipiodeiza.es/actualidad/tablon/ link to the electronic seat.
- Official municipal notice board (Sedipualba): https://sedeelectronica.municipiodeiza.es/tablondeanuncios/default.aspx
- Public RSS link exposed by the board: https://sedeelectronica.municipiodeiza.es/tablondeanuncios/tablon_rss.aspx
- Public archive/certificate view exposed by the board (“Obtener certificados de publicación”): https://sedeelectronica.municipiodeiza.es/tablondeanuncios/default.aspx?pub=false

The electronic seat identifies itself as “Sede Electrónica - IZA / ITZA”; the legal notice names Iza/Itza as the seat owner. The board is a Sedipualba hosted municipal board. The municipal homepage also links the Portal de Contratación de Navarra, which is an independent procurement service and is outside this municipal-board capture. The general Boletín Oficial de Navarra is likewise not included; it is a separate provincial gazette, not a dedicated Iza archive.

## Reader and observed coverage

The adapter requests the public current board and the separately exposed `pub=false` archive view, then fetches each notice detail page for available procedure/description/attachments. It does not filter notice subjects. IDs use the stable municipal board record number (`iza-sedipualba-<id>`). Dates are retained only when explicitly shown in the listing as publication and end dates. Notice links and same-seat document links are absolute HTTPS URLs.

Live capture through `municipio.anuncios_runner.update` wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` using the requested local evidence output directory. It returned 35 deduplicated records: five from the current published listing and 30 from the first archive page. The current RSS feed contained the same five published items. Available listing metadata includes title, publication date, end date and numeric notice ID; detail pages provide attachment URLs, and some provide procedure text. Original categories are not shown in the sampled list. The captured notice dates span 2025-12-18 to 2026-11-27; the 30 archive-page dates span 2026-04-27 to 2026-11-23. Many detail pages contain attachments.

## Partial coverage / blocked status

The archive page exposes a selector for **nine pages** (page 1 of 9 through page 9 of 9). Its pager is a stateful ASP.NET form control, not a normal next-page link. The adapter currently captures page 1 and sets `truncated=true`; archive pages 2–9 remain uncollected. Therefore the live capture is non-empty but does **not** satisfy the required full archive coverage, and this municipal adapter is blocked pending implementation and verification of the form postback pagination. The RSS feed only mirrors the five current published items, so it is not an alternative archive. No claim is made about older archived coverage beyond the exposed nine pages.

There is no verified reliable planning feed. The municipal site contains news and linked notices, but no complete structured planning inventory was confirmed; consequently `proyectos.enabled=false`. Licenses and schedule are disabled, and missing geocodes are not jittered.

## Verification

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_iza` passes the deterministic tests for a non-urbanism employment notice/date parsing and a multi-page next link. The live runner capture succeeded with records but has `truncated=true` because of the nine-page archive gap.

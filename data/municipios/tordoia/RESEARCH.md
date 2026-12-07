# Tordoia adapter research

## Official announcement sources

- Municipal e-office board (hosted by Deputación da Coruña): <https://sede.tordoia.gal/sxc/es/informacion/tablon/>. Its Spanish and Galician board pages expose the same announcement list. The board explicitly says it shows the 100 most recent notices and directs users to a search form for older notices. Because that search is term-driven and does not provide an enumerable archive, the adapter preserves the visible public list and sets `truncated`/`complete: false` to record the older archive coverage gap.
- Each board entry opens a municipal notice detail page, with the published headline, board section (for example `SECRETARIA`), explicit date, expediente where present, and attachment/publication receipt links. IDs use the stable notice program identifier from the source URL.
- The site footer links the general BOP da Coruña and independent procurement profile. These are mentioned as useful links but are not added as feeds: neither is a dedicated municipal board or issue archive.

## Live capture

Read-only capture ran through `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`.

- Result: 27 notices captured; `clicks: 3`; `truncated: true`; state `complete: false`.
- List pages visited: `https://sede.tordoia.gal/sxc/es/informacion/tablon/index.html?page=1`, `...?page=2`, `...?page=3`, and `...?page=4`. Pages 1–3 had 10, 10, and 7 notices; page 4 was the explicit empty end of the currently displayed list. All 27 individual notice detail pages were fetched.
- Explicit notice dates range from 2021-09-08 through 2026-11-23. Dates are read from each row/detail, not inferred from the URL.
- All 27 details exposed attachment links; 15 exposed an expediente field. Board section/category is retained as published. No other procedural field was exposed consistently.
- The captured rows include tax/ordinance changes, public information, jury candidate lists, and expropriation/energy notices. No subject filter is used.
- Gap: the e-office's own 100-most-recent/search notice means older notices may exist beyond this list; the search form cannot enumerate them without terms. No general BOP or standalone procurement feed is included.

## Planning and other feeds

- The municipality maintains a dedicated PXOM area at <https://www.tordoia.es/pxom-2/> and the adopted plan page at <https://www.tordoia.es/plan-xeral-de-ordenacion-municipal/>. The latter documents definitive approval by the municipality on 2018-10-04 and Xunta order dated 2018-12-07; it links the DOG and dedicated BOP notices and the complete plan documents. The PXOM index links the live “Modificación puntual nº 01 do PXOM de Tordoia” page at <https://www.tordoia.es/modificacion-puntual-no-01-do-pxom-de-tordoia/>. This is a verified municipal planning inventory, so `proyectos.enabled: true`; the adapter exports the modification page as a planning project without inventing a publication date or geometry.
- The municipality describes licence application services but no reliable public licence register was found. Licences remain disabled. No public schedule feed was verified, so schedule is disabled. Missing-coordinate jitter is disabled.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_tordoia` passed (1 test). The parser test covers a non-urbanism ordinance notice and two notices on a paginated board page.

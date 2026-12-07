# Fogars de la Selva: official notices and planning coverage

## Official sources

- Municipal announcements page: https://www.fogarsdelaselva.cat/ajuntament/anuncis-edictes
- Its “Accediu a l'e-Tauler” link redirects to the AOC e-Tauler for this entity: https://tauler.seu-e.cat/inici?idEns=808260009
- Official electronic headquarters: https://seu-e.cat/ca/web/fogarsdelaselva
- The headquarters' municipal notice-board directory page: https://seu-e.cat/ca/web/fogarsdelaselva/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis

The municipal announcements page describes e-Tauler as the certified electronic publication tool. Its AOC board exposes a public API at `https://tauler.seu-e.cat/api/edictes` and publicly lists active and archived notices. The reader obtains `totalPages`, follows every page, then reads each notice's public detail endpoint for classifications, descriptions, exposure dates, and document identifiers. No category, subject, or date filtering is applied. Document/diligence links are retained using their public AOC metadata endpoints. Detail failures keep the list notice where possible and mark the capture truncated.

The official site also has ordinary “Avisos” and news pages, but they are current website news/alerts rather than a certified public notice board or municipal gazette; they are not treated as formal notices. The separate Diputació de Barcelona general notice board is not a dedicated Fogars municipal board, so it is outside this capture. General provincial gazettes and the independent procurement service are also outside scope. The municipal page's e-Tauler link is the dedicated municipal mirror.

## Planning and other feeds

The electronic headquarters' transparency directory lists a planning/urbanism information section, but no reliable separate, structured municipal planning feed with current published records was verified. Therefore `proyectos.enabled` is false. Urbanism notices published in the e-Tauler remain included in the all-subject announcements capture. No public municipal licence register was verified (`licencias.enabled: false`). The schedule is disabled because no municipal calendar feed was verified.

Useful planning/transparency landing page: https://seu-e.cat/ca/web/fogarsdelaselva/govern-obert-i-transparencia/accio-de-govern-i-normativa

## Live capture record

Live read-only run: 2026-12-06, with the prescribed local Python and `manifest._output_dir` set to `evidence/`. The public capture wrote 207 unique notices to `evidence/anuncios.jsonl`; the state is `complete: false`, `clicks: 22` (pages traversed), and `rows: 207`.

The API reported `totalEdictes: 217` and `totalPages: 22`, but the pages returned 10 notices each on pages 1–20, 7 on page 21, and none on page 22. A separate read-only recount returned the same 207 unique IDs and no additional IDs; therefore the capture is explicitly marked truncated because the API's published total cannot be reconciled with its paginated list. There were no missing list pages, but ten notices implied by the API total were not retrievable from those pages. Keep the 207 collected records; do not treat the board as complete.

All 207 collected notices have a published date, from 2021-02-22 through 2026-07-28. 203 have an explicit withdrawal/end date. The detail endpoint supplied original classifications and description for all 207, including a subject category on 167 records. Each has document metadata identifiers; one notice also had an attachment in the `adjunts` field. Source procedure and expediente values were not supplied in these records and remain empty. Records include stable IDs, absolute notice detail URLs, source board URL, and document metadata endpoint links. The non-empty result and parser tests passed; the API total discrepancy is the known partial coverage gap.


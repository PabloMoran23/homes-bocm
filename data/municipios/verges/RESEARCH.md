# Verges municipal capture research

## Official notices

The [Ajuntament de Verges official site](https://verges.cat/seu-electronica/edictes-e-tauler/) labels its notice-board page “Edictes e-tauler” and links to the dedicated AOC e-TAULER for entity `1721160009`: [Verges e-TAULER](https://tauler.seu.cat/inici.do?idens=1721160009). The municipal `seu-e.cat` transparency page also links to the notice board. Both paths lead to the same AOC board; they are not independent lists.

The board is a public React application backed by `https://tauler.seu-e.cat/api`. The capture reads the entire public list for both source states: `1` (active) and `2` (finalized/archive), with 25 items per page and no subject, category, or date filters. It then reads each notice's public detail and signed-evidence endpoints for document links, case number, and source filename. Pagination is sequential; notice metadata requests run concurrently. Stable IDs contain the AOC entity and notice ID.

### Live capture

Ran `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/` on 2026-12-06. It returned `status: ok`, `rows: 231`, `clicks: 10`, and `truncated: false`; `evidence/anuncios_state.json` records `complete: true`. The 10 list pages were one active page and nine archive pages. Captured 6 active and 225 historical notices.

- Publication dates: all 231 present, from 2019-08-22 through 2026-12-04.
- End-of-display dates: 230 present.
- Description, original source category/classifications, expediente, and source filename: all 231 present.
- Original procedure: the API exposed none as a separate field. Original category and subcategory are retained without filtering.
- Document links: retained as stable AOC document-info URLs when supplied by notice details. Evidence URLs are also retained.
- Every notice is left `clase: pendiente` by the shared capture pipeline.

The municipal site and the dedicated board were reachable through public read-only access. No failed pages, page caps, loops, or metadata failures occurred. I found no separate municipal gazette or additional official notice list. The [general Butlletí Oficial de la Província de Girona](https://www.ddgi.cat/web/) and standalone procurement feed are useful references but are separate feeds, so they are not treated as missing from this municipal board capture. Notices may themselves refer to BOP publications.

## Planning output

Verges has a verified municipal planning publication: its official [POUM text-refós page](https://verges.cat/projectes-informes-i-memories/aprovacio-text-refos-del-poum/) exposes the plan's documents and normative material. The municipality also records the definitive approval in its [20 July 2023 POUM announcement](https://verges.cat/aprovat-el-nou-planejament-municipal-de-verges/). The [Catalan Planning Register (RPUC)](https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/) is the official public register for adopted planning instruments. Accordingly `proyectos.enabled` remains true and the adapter emits a POUM planning record distinct from notices. No project geometry or coordinates were verified, so those fields remain empty and `publication_ready` is false.

No public register of granted licences was verified. Licences and schedule capture stay disabled; missing-coordinate jitter stays disabled.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_verges` passes. Tests cover a non-urbanism employment notice, two archive pages, active/archive union, date normalization, evidence metadata, and a failed-page partial result.

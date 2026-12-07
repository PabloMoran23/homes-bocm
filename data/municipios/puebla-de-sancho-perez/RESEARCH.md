# Puebla de Sancho Pérez — INE 06108

## Official sources checked

- **Municipal electronic notice board:** [https://puebladesanchoperez.sedelectronica.es/board/](https://puebladesanchoperez.sedelectronica.es/board/) — live HTTP 200 on 2026-12-06. Identified as the municipality's Gestiona sede from its official portal and the municipal site's Sede Electrónica link. Captured through the shared `municipio.gestiona_board.read_board` reader without subject, category, or date filtering. This is the current public exposure list; the response exposed no “Mostrar más” control, so there were no additional pages to request.
- **Municipal portal:** [https://puebladesanchoperez.com/](https://puebladesanchoperez.com/) — HTTP 200. Its “Ver todos los Anuncios” link points to the municipal WordPress category [https://puebladesanchoperez.com/category/anuncios-doe/](https://puebladesanchoperez.com/category/anuncios-doe/). This is a municipal-curated list of historical links to individual BOP edicts, rather than a second current notice board or a dedicated BOP municipal issue archive. Its page returned five linked BOP notices (including repeated links), with older dates in October–November 2024. The destination documents are individual items in the general BOP. The BOP-wide feed is outside this municipal capture scope; the municipal category is retained here as a useful historic lookup link.
- The site also links the general provincial BOP at [https://www.dip-badajoz.es/bop](https://www.dip-badajoz.es/bop). It was not treated as a municipal board or dedicated municipal archive. Its employment tab at [https://bop.dip-badajoz.es/empleo/templeo/ofertas/6150](https://bop.dip-badajoz.es/empleo/templeo/ofertas/6150) is likewise a Diputación employment service, not a municipal board. Neither feed is folded into this capture.
- Municipal urbanism/navigation pages checked: [https://puebladesanchoperez.com/ayuntamiento/ordenanzas/](https://puebladesanchoperez.com/ayuntamiento/ordenanzas/) and [https://puebladesanchoperez.com/ayuntamiento/perfil-del-contratante/](https://puebladesanchoperez.com/ayuntamiento/perfil-del-contratante/). The public material checked did not expose a reliable, itemized planning-project feed. Therefore `proyectos.enabled` is false. No granted-licence feed was verified, so `licencias.enabled` is false. The general notice-board capture still includes notices of any subject.

## Live capture

Requested live read on 2026-12-06 with `municipio.anuncios_runner.update`; `manifest._output_dir` pointed to the local `evidence/` directory. Result: `status=ok`, 7 notices, 0 pagination clicks, `truncated=false` / state `complete=true`. Evidence files are `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The seven rows preserve the official preview-document URL, source-host identity and UUID-based stable ID, original title, expediente, procedure and category, plus description and publication date where shown. The board explicitly showed category `Anuncios` and procedure `Procedimiento Genérico` (four records) or `Modificaciones Presupuestarias` (three records). All seven had category `Anuncios`. Explicit publication dates span 2026-11-25 through 2026-12-03. No end dates or attachment links were separately exposed in the board rows. The live sample includes budget-credit exposure and livestock-pathway authorization notices as well as an auction notice; no category filters were used.

No capture gaps were reported by the live reader. The municipality's historic WordPress/BOP link archive is useful for lookups but is not a second dedicated live board. Individual BOP publications and procurement services are not represented as a general provincial feed here.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_puebla_de_sancho_perez` — 2 tests passed, including an employment (non-urbanism) notice and a two-page “Mostrar más” reader fixture.
- Live shared-reader capture via `anuncios_runner.update` returned seven rows, complete, with source evidence written locally as requested.

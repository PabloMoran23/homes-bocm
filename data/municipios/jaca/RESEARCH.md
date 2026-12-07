# Jaca — INE 22130

## Official notice sources

- [Municipal electronic seat](https://jaca.sedipualba.es/) identifies the Ayuntamiento de Jaca and links its [electronic notice board](https://jaca.sedipualba.es/tablondeanuncios/).
- The board's [current published notices](https://jaca.sedipualba.es/tablondeanuncios/default.aspx) is the primary list. The [public notice history](https://jaca.sedipualba.es/tablondeanuncios/default.aspx?pub=false) is a separate official archive headed “Histórico de anuncios”. The board also advertises its [official RSS feed](https://jaca.sedipualba.es/tablondeanuncios/tablon_rss.aspx).
- A notice detail is available at `https://jaca.sedipualba.es/tablondeanuncios/anuncio.aspx?id=<código>` and exposes the announcement code, dates, and attachment links.

## Live capture

The public read-only capture ran through `municipio.anuncios_runner.update` with the manifest's `_output_dir` set to `evidence/`. It completed with **40 unique notices** and `truncated=false`.

- Current board: 10 notices; archive: 30 notices; no overlap. Both listing pages returned HTTP 200 and exposed no further-page control at capture time. The adapter follows explicit next-page links if the board adds them. The RSS feed returned 10 current items and agreed with the live list.
- The adapter visited both lists, the RSS feed, and each of the 40 notice detail pages. It also submitted the four public area filters on the current list, using the form's current hidden state; these read-only requests mapped categories for all 10 current notices. The history page did not return per-notice area labels from its filters, so those 30 archived notices retain no category.
- Each of the 40 detail pages loaded successfully. The list/detail pages supplied an announcement code for every record, publication/exposure-start dates from **2026-09-29** through **2026-12-04**, and exposure-end dates from **2026-10-09** through **2027-02-18**. The notice detail pages had no non-empty description text. They exposed **43 attachment links** across the 40 notices. Procedure and expediente fields were not present in the public listing or detail markup and remain empty.
- The four current-list area labels are preserved as published: Recursos humanos (2), Secretaría (4), Tesorería (2), and Urbanismo (2). The capture includes employment, finance, public-session, terrace, planning, and other notices without keyword or subject filtering. Every row is marked `clase: pendiente` by the shared pipeline.
- Evidence includes `anuncios.jsonl`, `anuncios_state.json`, and 47 raw source responses in `evidence/` (both board pages, RSS, 40 details, and 4 filtered current-list responses). The source responses were HTTP 200. No records are taken from the general BOPH or an independent procurement service; Jaca's municipal board carries the dedicated notices and their attachments.

The RSS and public archive returned usable records, so capture is not blocked. An individual source/detail failure or a future pagination cap makes `truncated=true` while retaining recovered rows.

## Planning and other feeds

The municipality's [PGOU page](https://www.jaca.es/ayuntamiento/plan-general-de-ordenacion-urbana.html) is a categorized archive of plan documents, regulations, and modification files. It does not expose a reliable feed of current development-project records with stable project data and geometry. Accordingly, `proyectos.enabled=false`; PGOU-related public notices remain included through the notice board. The linked [Aragon planning register decision](https://idearagon.aragon.es/archivoSIUa/ConsultaDocumento?CODEXP=CPU-22%2F2022%2F242&FECHA=26%2F04%2F2023) is a specific decision, not a complete municipal project feed. No public register of granted licences was verified, so `licencias.enabled=false`. Scheduled ingestion is disabled and missing geocodes are not jittered.

## Validation and local evidence

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_jaca -v`: 4 tests passed, including a non-urbanism notice, explicit dates, attachments, and traversal of a two-page source with deduplication.
- Live runner result: `status=ok`, 40 rows, `truncated=false`; state records `complete=true`.
- Capture output and source evidence: `/home/pablo/.local/state/homes-luna-municipios/jobs/jaca/1/workspace/evidence/`.

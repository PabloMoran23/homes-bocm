# Benijófar — INE 03034

## Official notice sources

Live read on 2026-12-07 using the public, read-only municipal sources below.

- [Sede electrónica — Tablón de anuncios](https://benijofar.sedelectronica.es/board/) — HTTP 200. This is the official Gestiona board linked from the municipality's homepage and e-sede landing page. The shared Gestiona reader visited its first listing and made one session-bound “Mostrar más” request, collecting **21 notices**. It follows all exposed rows without subject, category, or date filters.
- [Municipal website — Tablón archive](https://www.benijofar.es/category/noticias/tablon/) — HTTP 200. The municipality homepage labels its Tablón section “Últimas publicaciones oficiales” and links to this archive. The dedicated WordPress category reports 7 posts. The public WordPress API was checked for the `tablon` category ID and returned all 7 posts on one page (`X-WP-TotalPages: 1`, `X-WP-Total: 7`); category names attached to each post are also preserved. No second archive page exists. All seven entries are included, including event and service notices as well as a historic procurement notice. The post archive is an additional publication list, not a procurement-platform feed.

The two sources yielded a deduplicated union of **28 notices** (21 Gestiona + 7 municipal archive). The live output state is complete (`truncated: false`). The capture visited two Gestiona listing pages and made three WordPress API requests (category identity, the one posts page, and the category-name lookup). Evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` in this job workspace. IDs use the Gestiona document identity or the WordPress post ID and remain stable across reads.

## Captured metadata

- All 28 records have an explicit publication date in the source, normalized to ISO `YYYY-MM-DD`; observed dates range from **2021-04-22** through **2026-12-04**. Dates are source publication dates, not the capture timestamp.
- All 28 preserve a source category. The 21 e-sede records also have expediente and procedure values. No source entry exposed a separately documented end date in this capture.
- 27 records have a source description or excerpt. Two archive posts expose attachment links. Gestiona records preserve the official preview-document URL; the shared reader also captures its document UUID, title, expediente, procedure and category.
- The live capture retains notices across employment, grants, governance, rules, urbanism, budget, and other categories. Every row remains `pendiente` for later classification.

## Planning and other feeds

No reliable, complete planning feed could be verified for the normal projects output. The municipal [download of documents page](https://www.benijofar.es/ayuntamiento/descarga-de-documentos/) directs users to the e-sede and the municipal site exposes individual historic planning documents, but neither establishes a current, complete feed of planning proceedings. The public [VAERSA planning detail for Benijófar](https://desarrollo.vaersa.org/Planificacion/DetallePlanesMunicipio/34) did not respond within an 8-second read-only request. Therefore `proyectos.enabled: false`; no static historic PDF is synthesized as a project. No public granted-licence feed was verified, so licenses remain disabled. Scheduling and missing-coordinate jitter are disabled.

Useful adjacent services include the municipality's [Perfil del Contratante](https://www.benijofar.es/ayuntamiento/perfil-del-contratante/), which points to the independent national procurement service, and the Diputación's general [BOP Alicante consultation service](https://sede.diputacionalicante.es/consultas-bop/). Neither is a dedicated municipal notice board/archive, so neither is part of this capture. Their omission does not make the municipal boards incomplete.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_benijofar` — 3 tests passed, including a non-urbanism employment notice and a mocked two-page archive proving page traversal.
- Live `municipio.anuncios_runner.update` with `manifest._output_dir` set to this workspace's `evidence/` — status `ok`, **28 rows**, `truncated: false`; all rows were pending classification.
- No external writes, deployment, GitHub operation, or database write was performed.

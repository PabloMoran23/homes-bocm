# Gata (10084): source research

## Official notice sources

- The live municipal sede identifies itself as Gata's official electronic office and links its own **Tablón de anuncios** at <https://gata.sedelectronica.es/board/>. It is an `espublico gestiona` board. The adapter calls the shared `municipio.gestiona_board.read_board` reader, which uses the session bound “Mostrar más” pagination and applies no subject, category, or date filters.
- Gata's municipal website links back to the sede and has a separate page explicitly titled **Tablón de anuncios**: <https://gata.es/index.php/inicio/noticias-y-tablon-de-anuncios>. This is a paginated Joomla/K2 list with attached files. It is captured as an official municipal archive, including all listed entries rather than only entries whose subject looks urbanistic or administrative. Entry descriptions and attachments are copied when exposed by the list page. The archive's listing does not expose publication dates in its current markup, so no dates are inferred from titles or attachment filenames.
- The sede home exposes useful general publication links to the <https://bop.dip-caceres.es/bop/index.html>, <https://doe.juntaex.es/> and <https://www.boe.es/>. The BOP is a general provincial gazette, not a dedicated Gata issue archive, so it is not crawled as a second feed. The separate <https://contrataciondelestado.es/> profile is an independent procurement service and is outside this municipal-board capture.

## Live capture and evidence

Capture run: 2026-12-06 using `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`.

- Gestiona: initial board request plus 2 “Mostrar más” AJAX requests; 21 notices; reader reported no truncation.
- Municipal website archive: 2 index pages visited (first page and `?start=14`); 21 entries; no next page remained. The public listing has no separate exposed archive beyond these pages.
- Combined result: 42 unique records, `complete: true`, no failed pages or page cap. IDs are stable and source-scoped: Gestiona IDs include a hash of the sede and document identity; web archive IDs include the Joomla article ID.
- Metadata present across the combined capture: title 42/42; explicit publication date 21/42 (all from Gestiona; range 2024-05-13 through 2026-12-04); end date 0/42; description 32/42; original category 21/42; procedure 21/42; expediente 21/42; attachments 12/42. The archive's 21 article URLs and available attachments are preserved as absolute HTTPS links.
- Preserved evidence files: `evidence/gestiona_board_first_page.html`, `evidence/municipal_archive_001.html`, `evidence/municipal_archive_002.html`, `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. The JSONL retains all extracted rows and original available Gestiona fields; source URLs point to the respective detail or preview pages.

The two sources contain notices about employment, subsidies, rules, meetings, planning and other matters. The capture keeps them all for later classification. The website archive includes older entries as offered by its public list; entries without dates remain undated.

## Planning, licences and other coverage

The current public municipal sources verified here do not expose a distinct, reliable planning inventory/feed separate from the notice board. Urbanism-related notices remain in the all-subject announcement capture; `proyectos.enabled` is therefore `false`. No public licence register was verified, so `licencias.enabled` is `false`. Scheduling is disabled and missing geocodes are not jittered. This does not claim that the general BOP or procurement profile is empty; they are separate services outside the requested municipal notice-board scope.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_gata` passes. Tests cover a non-urbanism notice and traversal of the second archive page.

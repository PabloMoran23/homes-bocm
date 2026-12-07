# Higuera de Vargas — INE 06066

## Official notice sources and capture

The official municipal website links to the [Sede Electrónica](https://higueradevargas.sedelectronica.es/), whose municipal notice board is [https://higueradevargas.sedelectronica.es/board/](https://higueradevargas.sedelectronica.es/board/). The board is Gestiona, so `anuncios_update` uses the shared `municipio.gestiona_board` reader with `anuncios.enabled: true` and the official board URL fixed in the manifest.

Live local capture on 2026-12-06 read the first board page and followed both exposed “Mostrar más” Wicket requests, for 3 responses total and 2 pagination clicks. It returned 21 notices with `truncated: false` / `complete: true`. All 21 records included a title, canonical public preview-document URL, document UUID, expediente, source category, description, procedure, and explicit publication date. Publication dates range from 2025-06-06 through 2026-12-03. No notice included an explicit end date. Source categories were: Anuncios (9), Empleo Público (5), Órganos de gobierno (3), Ayudas y Subvenciones (2), and Ordenanzas y reglamentos (2). All records remain `clase: pendiente`; no topic filters are applied. The employment notices demonstrate capture of a non-urbanism subject. The 3 tender documents presently listed on the municipal board are included because they are board notices.

The official [sede information page](https://higueradevargas.sedelectronica.es/info.0) exposes a shorter recent-notices section linking into the same municipal board. It is not a separate notice source. The board pages and their pagination responses offered no archive link, older/current toggle, or date/category filter. Thus the capture covers every row currently exposed by the live board, but the sede offers no public archive that could verify notices already removed from exposure. The public [municipal ordinances directory](https://www.higueradevargas.org/ordenanzas-municipales/) is a repository of regulatory documents, not a second notice board or gazette; it is useful for published rules but does not expose a notice archive. The general [BOP de Badajoz](https://www.dip-badajoz.es/) and the separate [state procurement platform](https://contrataciondelestado.es/) are not municipal dedicated board archives and are outside this capture. Their notice copies are captured when they are listed on the municipal board.

Local evidence is preserved in `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, and `evidence/raw/page-*.html` with the corresponding visited URLs. Preview-document URLs are the official public links supplied by Gestiona for each published file. Dates are normalized only from explicit source dates; no dates are inferred.

## Planning and licences

The municipal website has an ordinances repository and the sede catalog has an Urbanismo y Vivienda service category, but neither is a reliable feed of published planning cases or instruments. No municipal planning inventory/feed was verified. Therefore `proyectos.enabled: false`; the adapter returns disabled empty output for projects and licences. No coordinates or dates are inferred. `licencias.enabled: false`, `schedule.enabled: false`, and `geocode.jitter_missing: false`.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_higuera_de_vargas` passes. The deterministic test follows two pages and checks an employment notice as well as an additional notice, including explicit dates and original categories. A live `municipio.anuncios_runner.update` capture was written with `manifest._output_dir` set to the local `evidence/` directory.

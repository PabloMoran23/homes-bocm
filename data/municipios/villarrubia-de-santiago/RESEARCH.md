# Villarrubia de Santiago — INE 45195

## Official notices

- Main official municipal portal: https://www.villarrubiadesantiago.es/
- Official electronic office and notice board: https://villarrubiadesantiago.sedelectronica.es/board/
- The office home page also exposes a “Tablón de anuncios” with the same current notices: https://villarrubiadesantiago.sedelectronica.es/info.0 (the anonymous request redirected repeatedly during this check; the dedicated `/board/` endpoint works).
- The board is Gestiona. The manifest enables announcements and fixes its official `/board/` URL; capture uses the shared `municipio.gestiona_board` reader. The reader retains the official document preview URL, title, explicit publication date, expediente, procedure, category and description.
- No separate municipal archive or dedicated Diputación mirror was linked from the board page or its navigation. The returned board HTML contains 10 notice rows and no “Mostrar más”/`more_results` control, so the shared reader needed zero pagination clicks. It surfaced old rows dated 2012 as well as current rows. The live reader reports the exposed board complete; this does not establish an archive beyond what the authority exposes at this URL.
- The provincial BOP is a separate general gazette, and independent procurement services are not part of this municipal board capture. The Junta's general urban-planning agreements index is useful for related municipal planning decisions, but is not a dedicated mirror of the municipal board: https://urbanismo.castillalamancha.es/acuerdos-expedientes

## Live capture and metadata

Captured on 2026-12-06 using the requested local `anuncios_runner.update` call with `manifest._output_dir` set to the workspace `evidence/` directory. Result: `status=ok`, 10 rows, 0 clicks, `truncated=false`, state `complete=true`. Evidence is in `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, and the saved public response `evidence/board_source.html`.

All 10 were left `clase: pendiente`; no topic or date filters were applied. Original categories: 8 `Empleo Público`, 1 `Órganos de gobierno`, and 1 `Anuncios`. Explicit publication dates span 2012-05-16 through 2026-12-04. Each row has an official HTTPS preview-document URL, title, category, procedure, description, expediente and publication date. No end dates or direct attachment URLs were exposed in the board rows. The two employment records titled `anuncio` are distinguished by stable Gestiona document UUIDs and retain their distinct source descriptions/URLs.

## Planning and other outputs

The official Junta publishes province-wide urbanism case decisions and some Villarrubia-specific decisions, but research did not verify a complete, stable municipal planning register/feed suitable for complete project ingestion. Those decision publications are not a dedicated municipal board mirror. Accordingly, `proyectos.enabled=false`; the official index above is retained as a useful research link. `licencias.enabled=false`, `schedule.enabled=false`, and `geocode.jitter_missing=false`.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villarrubia_de_santiago`: 2 tests passed. They exercise a non-urbanism employment notice with the original category/date and shared-reader pagination over two pages with different categories.
- Live capture through `municipio.anuncios_runner.update`: 10 notices; complete on the publicly exposed board response.
- No authentication, write action, deployment, external database, GitHub operation, or database synchronization was used.

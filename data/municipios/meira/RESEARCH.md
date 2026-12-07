# Meira source research

## Municipal notices

The capture combines both official municipal publication sources:

1. [Sede Electrónica de Meira, Gestiona notice board](https://meira.sedelectronica.es/board/). The shared `municipio.gestiona_board.read_board` reader follows the Wicket “Máis” requests using the session cookie. The live read returned 45 current rows after 2 pagination clicks. It exposed title, publication date, expediente and procedure/category cells when present. Its document preview links are retained as absolute URLs. No subject filter is applied.
2. [Municipal website Tablon de anuncios archive](https://concellodemeira.com/category/tablon-de-anuncios/). The official archive is paginated and exposes its posts through the site's public WordPress REST API. The category endpoint reported 533 posts in its catalog count; the public published-post API returned 474 records on 5 pages. All 474 were captured. The API also showed the canonical archive links and post metadata; post content was read for descriptions and attachment URLs. This includes employment, ordinances, public events, services and other subject areas without filtering. The category's larger catalog count is not evidence that the extra entries are public: they are not returned by the public posts endpoint.

Live `anuncios_runner.update` capture on 2026-12-06 wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`: 519 unique stable IDs (45 Gestiona + 474 website posts), 7 pagination clicks in total, `truncated: false`. All 519 have a documented publication date, ranging from 2012-06-21 to 2026-12-01. Category metadata is present on all records; 380 have a description, 263 have at least one attachment (679 attachment links total), and 45 include expediente and procedure fields. No explicit end dates were present. The union had no exact title/date collisions between the two feeds.

Both sources responded during capture. No general BOP de Lugo feed or independent procurement feed was added: these are separate publications and are outside the municipal-board scope. The municipal website and sede are the relevant official channels verified for this capture.

## Planning output

[SIOTUGA's official Galicia planning inventory](https://siotuga.xunta.gal/siotuga/urb?lang=es_ES) has a specific [Meira inventory page](https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=27029). The verified row identifies the “Plan general de ordenación urbana”, says it is not adapted to the LOUG, and documents approval on 1977-12-29. The separate project output contains this current plan record and no inferred coordinates or publication date. This is an official inventory of the current planning instrument, not a comprehensive stream of plan modifications or other urban-development proceedings.

No complete public municipal licensing register was verified, so `licencias.enabled` is false. No official scheduling feed was verified, so `schedule.enabled` is false. `geocode.jitter_missing` is false.

## Test and capture

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_meira` passes (2 tests), including a non-urbanism notice and two-page traversal. The live notice capture used the same `municipio.anuncios_runner.update` path configured by the manifest, with its output directory set to `evidence/`.

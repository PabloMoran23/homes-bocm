# Oropesa (Toledo): sources and coverage

## Municipal notices

- Primary source: [Tablón de anuncios de la Sede Electrónica de Oropesa](https://oropesadetoledo.sedelectronica.es/board/), a public Gestiona board. The municipal home page [links to the tablón](https://oropesadetoledo.sedelectronica.es/info.0) and shows a subset of its newest notices. The reader uses the board itself, not the home page's abbreviated list.
- The board exposes a **Mostrar más** control implemented with Wicket AJAX. The shared `municipio.gestiona_board.read_board` reader follows it with the session cookie. The live reader made one AJAX request; the official response hid the “Mostrar más” component, confirming there were no further rows.
- Public capture: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`, written through `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`. It returned `status=ok`, 10 unique notices, `clicks=1`, `truncated=false` / `complete=true`. Thus two board responses were visited: the initial HTML page and one terminal AJAX response. The run was captured at `2026-12-06T02:26:31.327964+00:00`.
- Publication dates documented by the board range from `2026-08-31` through `2026-12-04`. Every captured row includes its official preview-document URL, title, expediente, procedure, category, description and publication date. None of the 10 rows gave an explicit end date in a board column. Examples cover employment (published `2026-12-04`), fiscal rules/budget (both `2026-11-25`), public paths/property (published `2026-11-19` and `2026-11-17`), and the public water regulation charges notice (`2026-08-31`). Original categories and procedures are retained; all records remain pending classification.
- The municipal website `https://www.oropesadetoledo.es/` returned HTTP 403 to the public read-only client during research. The official sede home page is reachable through web indexing but direct requests to `/info.0` redirected repeatedly in the live client. The board endpoint itself was publicly readable and its newest notices were also visible in the indexed home page.
- No separate public historical archive or second dedicated municipal notice mirror was exposed from the reachable board/home page or its navigation. This capture represents the notices currently exposed on the official board; it does not claim that removed/expired notices are available historically. No general BOP or independent procurement feed was merged into the notice set. The [Boletín Oficial de la Provincia de Toledo](https://bop.diputoledo.es/webEbop/) is useful for related official publication, but is a general provincial gazette rather than a dedicated Oropesa board.

## Planning, licences and other services

- The Ayuntamiento's official website is currently unavailable to the direct client (403), and no reliable, current municipal planning feed was verified. The official [BOP publication for the Plan de Ordenación Municipal de Oropesa y Corchuela](https://bop.diputoledo.es/webEbop/DocGet?id=19071305%3B0&insert_number=3534&insert_year=2019#page=1) establishes that a plan was published, but it is a static plan publication in the general BOP, not a feed of current projects or changes. The manifest therefore keeps `proyectos.enabled: false`; planning notices on the municipal board are still included in the all-subject announcement capture.
- No public register of granted licences was verified: `licencias.enabled: false`.
- No official publication schedule was verified: `schedule.enabled: false`. Missing geocodes are not jittered (`geocode.jitter_missing: false`).

## Validation

- `python -m unittest municipio.test_oropesa` passed (2 tests), using the requested local virtualenv Python. Tests cover a non-urbanism employment notice, preservation of source metadata, ISO conversion of an explicit publication date, stable document identity, and a two-page reader result with deduplication.

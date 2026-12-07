# Cuadros municipal sources

Research and live capture: 2026-12-06. The municipality is Cuadros (INE `24061`), in León, Castilla y León.

## Municipal notices

- Official electronic sede: <https://cuadros.sedelectronica.es/info.0>
- Official municipal notice board: <https://cuadros.sedelectronica.es/board/>
- The live board responds publicly and identifies itself as “Sede Electrónica de Cuadros” / esPublico Gestiona. Capture uses the shared `municipio.gestiona_board.read_board` reader through `municipio.anuncios_runner.update`; it follows the board's “Mostrar más” Wicket pagination and does not filter by category or subject.
- Pages visited in the live capture: 1 board listing page; 0 pagination requests/clicks. Four notices were returned, all captured with `clase: pendiente`. The reader reported `truncated: false` and the runner wrote `complete: true`.
- Current listed notices span 2026-05-29 through 2026-11-10. Explicit metadata in the rows includes title, expediente, procedure, original category, description, publication date, stable Gestiona document ID, and the absolute official preview-document URL. Categories observed include `Ayudas y Subvenciones` and `Anuncios`; titles cover a provincial plant-distribution subsidy, sports and health activity classes, and employment-plan selection/subsidy notices. No urban-planning-only filter was applied.
- The board HTML contains no archive/history or previous-page links. The four preview pages were also visited and preserved. Three preview pages exposed an absolute `/preview/pdf/...` source attachment link; the fourth did not expose a PDF attachment link in the page checked. The stable public preview URL is retained in each captured row and opens the official document view. The shared Gestiona row contract does not emit the preview page's embedded attachment href separately.
- The official municipal website describes its news area as containing “bandos y notas de prensa”: <https://ayuntamientodecuadros.es/>. During the live review, the municipal home page and relevant pages (including `https://ayuntamientodecuadros.es/ayuntamiento/normativa-urbanistica-municipal/`) redirected to `https://formacionmoodle.es/`. The news/bandos pages could not be inspected as official source pages while this redirect is in place. The reachable official electronic notice board is captured completely; the separately described municipal news/bandos area remains an access/coverage limitation requiring follow-up once the municipal domain is restored. The general BOP de León is useful for cross-checking legally published municipal acts, but is not ingested as a municipal-dedicated gazette or mirror. Likewise, the independent procurement profile is outside this municipal-board capture.

Live output and source evidence are in the supplied evidence directory: `anuncios.jsonl`, `anuncios_state.json`, `board_page_1.html`, and `notice_1_preview.html` through `notice_4_preview.html`.

## Planning and licences

- The town's official indexed urban-planning page is <https://ayuntamientodecuadros.es/ayuntamiento/normativa-urbanistica-municipal/>. It currently redirects to an unrelated external host rather than exposing a verifiable municipal plan inventory. No reproducible, live municipal planning feed was verified, so `proyectos.enabled` is false.
- The Junta de Castilla y León maintains the official PLAU portal at <https://servicios.jcyl.es/PlanPublica/default_plau.do>. Its existence was verified, but a Cuadros-specific feed/list suitable for a deterministic adapter was not verified during this research. It is not treated as a verified project feed.
- No reliable public register of granted licences was verified; `licencias.enabled` is false. `schedule.enabled` is false and `geocode.jitter_missing` is false.

## Local verification

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cuadros` passes. The deterministic parser test verifies that a non-urbanism employment notice is retained with its source category and procedure and that the reader follows a second listing page.

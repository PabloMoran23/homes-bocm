# Callosa d'en Sarrià source research

## Official announcements

- Municipal electronic notice board: https://callosadensarria.sedelectronica.es/board/
- Official e-office landing page (links to the board): https://callosadensarria.sedelectronica.es/info.0
- Platform: Gestiona (`*.sedelectronica.es`); captured with the shared `municipio.gestiona_board.read_board` reader. The manifest explicitly enables announcements and sets the official board URL.
- The board returned 25 notices. The reader visited the initial board page and made one Wicket “Mostrar más” request; it reached the end (`clicks=1`, `truncated=false`). There were no further exposed list pages or an archive control on the board. The capture covers notices currently exposed by that board; it does not infer a historical archive.
- Capture output: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. All 25 rows remain pending classification. Original categories: Anuncios (20), Urbanismo (4), Bandos (1). Each row exposed a title, publication date, expediente, procedure and description; the shared reader preserved the official preview-document URL. No end dates were present.
- Explicit publication dates ranged from 2013-07-05 to 2026-12-04. The 2013 dates are retained as published by the current board. The capture included non-urbanism material (for example electoral, property-registration and plenary notices), without subject filtering.
- The general Boletín Oficial de la Provincia de Alicante and independent procurement profile are separate feeds, not dedicated municipal board archives, and are outside this capture. The municipal website points to the e-office board.

## Planning feed

- The official municipal planning page is https://www.callosa.es/el-ayuntamiento/estructura-municipal/concejalias/urbanismo/planeamiento-urbanistico/ . It publishes the PGOU and planning documents directly as municipal PDFs, so `proyectos.enabled` remains true.
- The deterministic inventory parser identifies 22 linked PDF documents on that page, including planning text, maps and supporting documents. This is a document inventory, not a feed of individual planning cases; no publication dates or project coordinates are inferred. Geometry is unavailable and `publication_ready` is false.
- The inventory request returned HTTP 200 after following the official URL. The host presented a TLS certificate that failed local verification, so the adapter uses `verify=False` for this read-only official page. The board capture itself succeeded with the shared reader.

## Other settings

- `licencias.enabled=false`: no separate reliable public licence register was verified.
- `schedule.enabled=false`; `geocode.jitter_missing=false`.
- Stable notice IDs come from the shared Gestiona reader and include the source host and document UUID.

## Validation

- `python -m unittest municipio.test_callosa_d_en_sarria`: 2 tests passed, including a non-urbanism notice and a two-page reader fixture.
- Live `municipio.anuncios_runner.update` with `manifest._output_dir` set to the workspace `evidence/`: `status=ok`, 25 rows, 1 pagination request, `truncated=false`.

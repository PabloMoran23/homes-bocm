# Otívar municipal source research

## Official notices

The official [Otívar electronic board](https://otivar.sedelectronica.es/board/) is hosted by Gestiona at `otivar.sedelectronica.es`. The [official sede home](https://otivar.sedelectronica.es/info.0) links to the board. It is the only municipal notice list found, and the shared `municipio.gestiona_board.read_board` reader captures its full current listing, including every subject and category. The reader retains each board document's stable Gestiona ID, preview URL, title, explicit publication date, expediente, procedure, original category, and description when present.

Live capture on 2026-12-06 UTC (2026-12-07 local): one board page visited (`/board/`), zero “Mostrar más” requests, three notices, `truncated=false` and `complete=true`. The captured publication dates are 2026-11-19, 2026-10-05, and 2025-01-22. Captured notice examples include census exposure, an election bando, and the definitive jury-candidate list; the latter two confirm the listing is not limited to urbanism. Exact fields and source URLs are preserved in `evidence/anuncios.jsonl`; the reader's completeness state is in `evidence/anuncios_state.json`.

The live board contains no archive control or historical-list link. The [official transparency catalog](https://otivar.sedelectronica.es/transparency) is a separate catalog, not an archive of board publications; it currently shows 2 economic, 9 procurement, and 1 urbanism/public-works/environment documents. Its [urbanism document](https://otivar.sedelectronica.es/preview-document/245d33c5-2eb7-424c-95dd-f70cd0fbff8f) is a useful related link, but this catalog is not presented as a notice archive and is not merged into the notice feed. The official sede also exposes an “Archivo” procedure for archive inquiries, not an online publication archive.

The general [Boletín Oficial de la Provincia de Granada](https://bop.dipgra.es/) is a useful source for legally required municipal publications, but is a province-wide gazette rather than a dedicated Otívar board or issue archive. Per scope, it is not included in this capture. No other dedicated official Otívar board mirror was found. Independent procurement services are likewise outside the municipal notice capture.

## Planning and other feeds

The transparency catalog contains some urbanism-related documents but does not expose a reliable, complete planning/project feed. No dedicated municipal planning inventory was verified. Therefore `proyectos.enabled` is false with the coverage reason in the manifest. Planning notices published on the official board remain included in the all-subject announcement capture. `licencias.enabled` and `schedule.enabled` are false, and missing geocodes are not jittered.

## Verification

`python -m unittest municipio.test_otivar` passes with the specified local Python. The tests verify delegation to the shared Gestiona reader and pagination across multiple pages while retaining a non-urbanism notice. The requested live `municipio.anuncios_runner.update` capture returned 3 rows, 0 pagination clicks, and no truncation.

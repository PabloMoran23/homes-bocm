# Artana municipal sources

Research and live capture performed on 2026-12-06.

## Official notices

- **Main and only identified municipal notice board:** [Artana e-sede notice board](https://artana.sedelectronica.es/board/). The municipal website's [municipal procedures page](https://www.artana.es/tramites-del-ayuntamiento/) says its procedures are in the e-sede; its global [e-sede link](https://artana.sedelectronica.es/) resolves to the same official service. The board is Gestiona, so `anuncios.enabled: true` and `anuncios.board_url` are configured and the shared `municipio.gestiona_board` reader is used.
- The board's exposed list was read without filters. On the capture date it displayed seven rows and no “Mostrar más” control, so there were no additional pages to request. The public page has category/search controls but no advertised archive/history link. No separate official municipal notice archive or dedicated Diputación mirror was found. Consequently the capture covers the complete list currently exposed by this board; it does not claim historical notices that have expired and disappeared from the public list.
- The main municipal site has a [municipal regulations page](https://www.artana.es/normativa-municipal/) linking specific regulations and the transparency portal. These are reference/document pages, not an additional notice list, and are not an archive of all notices.
- A notice's stable official URL is its e-sede `preview-document/<UUID>` page. Those pages expose document information and a “Descargar una copia” action; the shared reader preserves the public preview URL and the identifiers/metadata exposed by the board. It does not resolve session-specific download actions into separate attachment URLs.
- A general provincial gazette and independent procurement service were not included: neither was identified as a dedicated municipal board or issue archive. The e-sede also links a profile-of-contractor service, which is outside the defined municipal notice-board scope.

## Live capture

Ran `municipio.anuncios_runner.update` with the manifest's `_output_dir` set to `evidence/`. It completed successfully: **7 notices**, **1 page visited** (the board URL above), **0 pagination clicks**, `truncated=false` and `complete=true`. Evidence is in `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, `evidence/artana_capture_evidence.json` and the saved board HTML. All seven records are marked `clase: pendiente` by the shared pipeline.

The listing supplied a title/document name, expediente, procedure, original category, description, preview URL and publication date for every row. It supplied no end date. Publication dates range from 2026-11-20 to 2026-12-04:

| Publication date | Rows | Original categories / procedures observed |
| --- | ---: | --- |
| 2026-12-04 | 1 | Anuncios — Calidad Ambiental |
| 2026-12-03 | 2 | Anuncios — Subvenciones Solicitadas a Otra Administración; Anuncios — Procedimiento Genérico |
| 2026-11-26 | 3 | Anuncios — Subvenciones Solicitadas a Otra Administración (2); Órganos de gobierno — Convocatoria de El Pleno |
| 2026-11-20 | 1 | Anuncios — Padrón Municipal de Habitantes (Modificación de Datos) |

This includes non-urbanism examples (employment selection, subsidy-related proceedings, a plenary notice, padrón and an environmental bando). No subject, category or date filters were applied.

## Planning and other feeds

- The official regional [VAERSA planning detail for Artana](https://desarrollo.vaersa.org/Planificacion/DetallePlanesMunicipio/157) confirms INE 12016 and exposes forestry/fire planning records (including a PLPIF resolution dated 2021-07-20 and a 2021 PLQ). Its LOTUP row says “En tramitación” and has no approval date. It is not a reliable general inventory of municipal urban projects or an urban-planning feed, so `proyectos.enabled: false`; urban-planning notices published through the municipal board are still included in notice capture.
- The municipal [departments page](https://www.artana.es/departamentos/) identifies Urbanismo and building permits as a municipal department, but does not publish an open inventory of projects or licences. There is no verified public grant/licence feed configured; `licencias.enabled: false`.
- The official [municipal regulations page](https://www.artana.es/normativa-municipal/) provides a finite set of regulations and links to transparency. It is useful for context but does not establish a complete, regularly updated project feed.

No coordinates were inferred. `schedule.enabled` is false and `geocode.jitter_missing` is false.

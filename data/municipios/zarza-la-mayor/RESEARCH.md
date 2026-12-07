# Zarza la Mayor: notice board and planning source research

## Official notice sources

- **Primary municipal notice board:** [https://zarzalamayor.sedelectronica.es/board/](https://zarzalamayor.sedelectronica.es/board/) on the Ayuntamiento's official Gestiona electronic office. Capture uses the shared `municipio.gestiona_board.read_board` reader, with `anuncios.enabled: true` and this exact `anuncios.board_url` in the manifest.
- **Other municipal website pages reviewed:** [municipal portal](https://www.zarzalamayor.es/municipio), [urbanismo, obras públicas y medioambiente](https://www.zarzalamayor.es/urbanismo), [empleo público](https://www.zarzalamayor.es/empleo-publico), [subvenciones y ayudas](https://www.zarzalamayor.es/subvenciones-y-ayudas), and [publicaciones oficiales](https://www.zarzalamayor.es/publicaciones-oficiales). These pages provide general descriptions but no additional active official notice list or archive. The urbanism page exposes a generic environmental assessment link, not a document inventory or reliable planning feed.
- The board's fetched HTML contains one municipal board link and no exposed archive link, older-page control, or second announcement list. The reader found no next-page control during the live capture. Thus no public board archive was offered on the reviewed board page.
- The portal links the [Boletín Oficial de la Provincia de Cáceres](https://bop.dip-caceres.es/) as a publication service. The BOP is a general provincial gazette, not a dedicated municipal board or issue archive, so it is not merged into this capture. Its municipal notices and the municipal [Bandomovil information channel](https://www.bandomovil.com/zarzalamayor) may be useful for discovery, but are not additional dedicated official board feeds.

## Live capture

Ran `municipio.anuncios_runner.update` with the manifest's `_output_dir` set to the workspace `evidence/` directory, using the requested local Python environment. The fetch returned HTTP 200 from the board URL.

- Pages visited: `https://zarzalamayor.sedelectronica.es/board/` (one page; 0 pagination clicks).
- Result: 4 notices, `truncated: false`, `complete: true`; all rows were retained with `clase: pendiente`.
- Metadata present across the rows: globally stable Gestiona IDs, official preview-document URLs, titles, expediente, original procedure, original category, description, and publication date. There are no separate attachment links exposed in the board rows.
- Source publication dates: `2026-10-15` (2 notices), `2026-11-10` (1), and `2026-11-11` (1). End dates were not supplied in the listing. Dates in descriptions are retained as source text and are not interpreted as publication dates.
- Evidence output: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The live board was accessible and nonempty. The capture is complete for currently exposed board notices; it does not claim historical notices beyond what the official board currently exposes.

## Planning and other feeds

No reliable municipal planning feed was verified. The official urbanism page does not expose a current list of plans, planning notices, or projects. Therefore `proyectos.enabled: false` is set and the normal project output is disabled pending a verifiable source. `licencias.enabled: false` because no public register of granted licences was found. Schedule output is also disabled. No coordinates or dates have been inferred.

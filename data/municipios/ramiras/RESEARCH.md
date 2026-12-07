# Ramirás: research and capture coverage

Research performed and live capture: 2026-12-06.

## Official municipal sources

1. **E-sede public notice board:** [https://ramiras.sedelectronica.gal/board/](https://ramiras.sedelectronica.gal/board/)
   - Direct public read returned HTTP 200. This is the official “Taboleiro de anuncios” and exposes document, expediente, procedimiento, categoría, descripción and publication date columns.
   - The live page exposed 7 notices on 1 page. All 7 had an expediente, procedure, category, description, document link and publication date. Publication dates ran from 2026-10-14 through 2026-12-03. No end dates were shown.
   - The page exposed no next-page control during the capture. The adapter follows standard next-page links if present and marks capped, repeated or failed page walks as truncated.
2. **Municipal “Bandos e anuncios” archive:** [https://www.concelloderamiras.gal/bandos/](https://www.concelloderamiras.gal/bandos/)
   - Direct public read returned HTTP 200. Its exposed archive contained 10 notices with 12 attached files in total. The entries cover subsidies, an energy project public notice, tax collection, census, employment selection, water notices and other municipal notices.
   - The archive does not give publication dates, expediente numbers, or procedure/category fields for these entries. Those fields are left blank; dates mentioned in prose or inferred from attachment filenames are not treated as publication dates.
   - No pagination link was exposed on the page. The adapter follows exposed next-page links if the archive is paginated in a future capture.

The two lists yielded 17 distinct captured records (7 e-sede and 10 municipal archive records); no exact duplicate document links were exposed. The shared runner marked all 17 `pendiente` and the capture complete. E-sede categories were `Anuncios` (6) and `Orzamento` (1); procedures were preserved as shown. The municipal archive did not label category or procedure. Every record has a description and at least one source or attachment link. Dates were available for the 7 e-sede records only: 2026-10-14, 2026-10-20, 2026-11-10, 2026-11-21, 2026-11-25, 2026-11-27 and 2026-12-03.

## Other official links and scope

- The [municipal home page](https://www.concelloderamiras.gal/) links to the e-sede, the [BOP Ourense](https://bop.depourense.es/) and the [Diario Oficial de Galicia](https://www.xunta.gal/diario-oficial-galicia). BOP Ourense and DOG are general provincial/regional gazettes, not dedicated Ramirás board archives, so they are not crawled as independent feeds. The e-sede contains Ramirás-specific notices and is captured above.
- The municipal navigation also exposes [Novas](https://www.concelloderamiras.gal/novas/) and [Subvencións](https://www.concelloderamiras.gal/subvencions/), which are news and funding-information pages rather than notice-board archives. Public notices found in the dedicated “Bandos e anuncios” list are included regardless of subject.
- The municipal site’s e-sede landing links to `/info.2`, and generic `/info.0` and `/info.2` requests looped through redirects during research. The explicitly linked, dedicated `/board/` endpoint works publicly and exposed the board content, so this landing-page behavior did not prevent capture.

## Planning and other feeds

The municipal site exposes individual planning-related notices in the captured board, including the Cantanarrás wind-park public notice. Research did not find a reliable, complete feed of current municipal planning cases separate from the notices. `proyectos.enabled` is therefore false; planning-related public notices remain in the announcement capture. No reliable public register of granted licences was found (`licencias.enabled: false`). Schedule collection is disabled.

## Live evidence

The requested `municipio.anuncios_runner.update` capture ran with `manifest._output_dir` set to the workspace `evidence/` directory.

- [evidence/ramiras-sede-board.html](/home/pablo/.local/state/homes-luna-municipios/jobs/ramiras/1/workspace/evidence/ramiras-sede-board.html): raw e-sede board response, HTTP 200, 34,798 bytes, 7 parsed records.
- [evidence/ramiras-municipal-bandos.html](/home/pablo/.local/state/homes-luna-municipios/jobs/ramiras/1/workspace/evidence/ramiras-municipal-bandos.html): raw municipal archive response, HTTP 200, 313,611 bytes, 10 parsed records.
- [evidence/anuncios.jsonl](/home/pablo/.local/state/homes-luna-municipios/jobs/ramiras/1/workspace/evidence/anuncios.jsonl): 17 notices captured, all pending classification.
- [evidence/anuncios_state.json](/home/pablo/.local/state/homes-luna-municipios/jobs/ramiras/1/workspace/evidence/anuncios_state.json): `complete: true`, 17 rows, no truncation.

No source denied public access during the live capture. The live reader visited both source pages once each; neither had additional pages exposed.

# O Saviñao (27058)

## Official announcement sources

- **Municipal electronic notice board:** [https://concellodosavinao.sedelectronica.gal/board/](https://concellodosavinao.sedelectronica.gal/board/). The public page identifies the platform as esPublico Gestiona and exposes the board's `Mostrar máis` Wicket pagination. The manifest enables announcements and points `anuncios.board_url` to this URL; the shared `municipio.gestiona_board` reader handles pagination and keeps every row without category or date filters.
- **Municipal website:** [https://www.xn--concellodosaviao-kub.com/](https://www.xn--concellodosaviao-kub.com/) links visitors to the electronic seat. No separate full municipal notice board was found on the website.
- **Archive check:** the seat's `Arquivo` menu link resolves to `/dossier.1`, a procedure for requesting access to archival records. It is not a public notice archive or historical board list. The board itself exposes only its paginated public notice list. No separate board archive was found in the board or seat navigation.
- **Deputación de Lugo:** its employment-program pages (for example [Reforzo do Emprego 2026](https://www.cultura.deputacionlugo.gal/es/node/83761)) list specific employment-program calls and link to documents, but are not a dedicated mirror of the municipality's complete board. They are useful related links, not a complete notices feed. The general [BOP de Lugo](https://deputacionlugo.gal/gl/boletin-oficial-da-provincia-de-lugo) is a provincial gazette, outside this municipal capture; separate procurement services are likewise outside scope.

## Live announcement capture

Captured on 2026-12-05 UTC through `municipio.anuncios_runner.update`, with `manifest._output_dir` set to the job's `evidence/` directory. The run returned `status=ok`, 20 rows, 2 `Mostrar máis` clicks, and `truncated=false` (`complete=true`). The reader visited the initial board and two Wicket AJAX pages: the first two contained 10 rows each and the terminal response contained no additional rows. See `evidence/board-pages.json`, the three `evidence/board-*.html` captures, `evidence/anuncios.jsonl`, and `evidence/anuncios_state.json`.

All 20 rows had a title, notice URL, publication date, expediente, category, description, procedure, and Gestiona document ID. No row exposed a closing date. Publication dates range from 2023-07-12 to 2026-12-04. Captured categories: Anuncios (13), Emprego Público (4), Bandos (2), and Órganos de goberno (1). All categories were retained; the `clase` counts in the runner output are classification metadata, not capture filters. The board returned all 20 rows as a complete current-board snapshot. This does not claim a historical notice archive, which the seat does not expose as a public board list.

## Planning source and output

- **SIOTUGA urbanism inventory:** [https://siotuga.xunta.gal/siotuga/urb?lang=es_ES](https://siotuga.xunta.gal/siotuga/urb?lang=es_ES), the Xunta de Galicia's official planning inventory. Its row for INE 27058 gives “Normas subsidiarias de planeamiento”, approval date 1983-12-16, and status “Planeamiento general no adaptado a la LOUG”; it links to [the municipal inventory record](https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=27058). This verified planning record is kept in normal project output, separate from announcements (`evidence/proyectos.jsonl`). No dates or coordinates were inferred.
- Coverage is limited to the general planning instrument verified in SIOTUGA. No complete public inventory of amendments or planning cases in progress was verified. The feed's WMS link is a map service, not a verified project geometry for this record; output geometry is therefore unavailable.

## Validation and evidence

Ran `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_o_savinao -v`: 2 tests passed. The board regression test uses a non-urbanism notice and verifies that the shared reader follows a second page and keeps both records. The planning parser test verifies the municipal inventory link and only the explicitly labeled approval date. Raw board pages and the SIOTUGA page are preserved in `evidence/`.

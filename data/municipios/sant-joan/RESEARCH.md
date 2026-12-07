# Sant Joan (07049) — municipal sources

## Notice board

- Official municipal e-office home: <https://santjoan.sedelectronica.es/info.0>
- Official notice board: <https://santjoan.sedelectronica.es/board/>
- Adapter configuration: the manifest enables announcements and points `anuncios.board_url` to the Gestiona board. `municipio.anuncios_runner.update` therefore uses the shared `municipio.gestiona_board.read_board` reader, with no subject, category, or date filtering.
- The board response was fetched successfully (HTTP 200). It exposed two current rows, both with document preview links, title, expediente, procedure, original category, description, and publication date. Publication dates returned by the source were `2026-12-04` and `2026-11-23`. The live capture wrote 2 pending-classification records, made 0 “Mostrar más” requests, and reported `truncated: false` / `complete: true`.
- The page exposes a search form and a current-announcements table. Inspection found no archive/historical-board link or separate historical list on the e-office; `?page=N` is not used as pagination by the shared reader. There was no additional dedicated municipal mirror or municipal gazette archive found. Thus capture is complete for the currently exposed board; historic announcements not displayed on that board are unavailable through the verified source.
- One retained notice is an employment selection act (“Acta del tribunal qualificador”); this confirms non-urbanism announcements are captured. The second is a Junta de Govern Local meeting notice. Both remain `pendiente` for later classification.

## Planning feed

- The official municipal page linked from the municipality's “Normes Subsidiàries” feature was inspected: <https://ajsantjoan.net/en/node/2302>.
- The adapter extracts the authority's linked planning documents, including municipal-hosted PDFs and Google Drive links explicitly published from this official page. It returned 7 records in the live capture. These have stable IDs derived from their official document URLs, and no dates or coordinates are inferred. The source also exposes an attached planning PDF marked `2026-05-05`; individual linked planning documents do not each carry a documented date in the page inventory, so the adapter leaves their dates empty.
- Additional useful official planning links: <https://ajsantjoan.net/ca/normes-subsidiaries-de-sant-joan> and the Consell de Mallorca planning portal <https://www.coaatmallorca.com/PlaneamientoUrbanistico/index.html>. The latter describes current Sant Joan NNSS and is a useful mirror, but it was not needed for this capture.

## Other official sources considered

- The municipal site links to the State Procurement Platform. It is a separate procurement service, so it is not included in the municipal board capture: <https://contrataciondelestado.es/>.
- The official BOIB is a general Balearic gazette, not a Sant Joan-dedicated gazette archive. It is outside this municipal capture; municipal BOIB citations remain useful for provenance and legal publication dates: <https://www.caib.es/eboibfront/>.
- The municipal “Arxius i Documents” site is a general files archive rather than a dedicated notice board: <https://ajsantjoan.net/ca/files-and-documents>. It was not used as an announcement list because it is not represented as a complete municipal notice archive.
- No reliable public planning-application feed, granted-licence register, or scheduled execution feed was verified. The manifest keeps licences and schedule disabled. The official Normes Subsidiàries document inventory is available, so projects remain enabled for this distinct planning output.

## Verification

- `python -m unittest municipio.test_sant_joan`: 3 tests passed, including retention of a non-urbanism notice and a simulated additional Gestiona page.
- Live local capture: `anuncios_runner.update` returned `status: ok`, 2 rows, 0 clicks, not truncated. The separate planning adapter returned 7 rows. Captured local outputs and source-page HTML snapshots are in `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, `evidence/proyectos.jsonl`, `evidence/sant_joan_board.html`, and `evidence/sant_joan_planning.html`.

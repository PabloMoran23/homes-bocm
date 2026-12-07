# Campanario municipal sources

## Notice board

- Official municipal electronic office: https://campanario.sedelectronica.es/info.0
- Official public notice board (Gestiona): https://campanario.sedelectronica.es/board/
- The municipal website also links to this same board at https://web.campanario.es/ (footer/header links label it “Tablón de Anuncios”). This is a mirror link, not a second feed.
- The board is a Gestiona board, so `anuncios.enabled: true` and its official `anuncios.board_url` use the shared `municipio.gestiona_board` reader. It captures all categories without filtering and keeps source category, procedure, description, expediente, document URL and explicitly published date.
- The board page exposed one current list page and no “Mostrar más”/next-page control during the 2026-12-07 capture. Its public list contained seven records; the shared reader completed with `clicks: 0`, `truncated: false`. It is an active-exposure board, so this is not a historical archive. No separate municipal board archive was exposed by the inspected board or municipal home page.
- Live output is preserved in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`; the source HTML snapshot is `evidence/campanario-board.html`.

### Capture inventory (2026-12-07)

Seven notices were returned, all with stable Gestiona document IDs and absolute preview-document links. Source publication dates span 2026-07-20 through 2026-12-04. The board explicitly supplied title, expediente, procedure, category, description, publication date, and document link for every captured row; no end date or separate attachment list appeared in the row data. Five were categorized “Empleo Público” (expediente 467/2026; Selecciones de Personal y Provisiones de Puestos), one “Ordenanzas y reglamentos” (417/2026; Aprobación o Modificación de Ordenanza Fiscal Reguladora), and one “Presupuesto” (333/2026; Elaboración y Aprobación del Presupuesto). Dates by record: 2026-12-04, 2026-11-25, 2026-11-24, 2026-11-23, 2026-10-13, 2026-09-29 and 2026-07-20. New rows remain `clase: pendiente` as required.

## Other official publication services

- The municipal electronic office has a separate “Perfil de contratante” service link. It is a procurement service, not the municipal board, and is outside this board capture. Useful link: https://campanario.sedelectronica.es/ (service catalog).
- The general Boletín Oficial de la Provincia de Badajoz is a useful publication source but is not a dedicated Campanario municipal board or issue archive, so it is outside this municipal capture. Useful link: https://www.dip-badajoz.es/bop/.
- The municipal site’s “Tablón de Anuncios” link points to the Gestiona board above. No second municipal publication list/archive was found.

## Planning and licences

The official office catalog contains an “Urbanismo y Vivienda” competence/trámite section, but the inspected public pages provide no reliable, continuously maintained inventory/feed of planning instruments or planning cases. Consequently `proyectos.enabled: false`; planning notices that the municipality publishes on the official notice board are still included with all other notices. No public register of granted licences was verified, so `licencias.enabled: false`. `schedule.enabled: false` because no scheduling source was established. No dates or coordinates were inferred.

## Verification

On 2026-12-07 the public board page returned successfully. The homepage `info.0` path redirected repeatedly in direct HTTP access, but the board endpoint itself was public and readable; the board endpoint is the configured source. A live `municipio.anuncios_runner.update` capture wrote seven rows and a complete state. `python -m unittest municipio.test_campanario` passed two deterministic parser/reader tests, covering a non-urbanism notice and a second page.

# Meruelo: official publication sources

## Municipal notices

- **Official electronic notice board:** [https://meruelo.sedelectronica.es/board/](https://meruelo.sedelectronica.es/board/)
- Platform: Gestiona (`meruelo.sedelectronica.es`). The manifest enables announcements and points to this exact official board URL; the shared `municipio.gestiona_board.read_board` reader follows the session-bound “Mostrar más” pagination and does not filter by subject or category.
- The board response exposed 10 active notices. It exposed a “Mostrar más” request; the live read made 1 pagination request, reached the end, and returned `truncated: false`. No separate historical/archive control or archived notice listing was exposed from the board page. This is coverage of the accessible municipal board, not the general BOC archive.
- Live capture via `municipio.anuncios_runner.update` wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`; state says `complete: true`, `rows: 10`, `clicks: 1`. All records are left with `clase: pendiente` by the shared pipeline.
- Captured publication dates explicitly shown by the board range from `2024-12-19` to `2026-12-01`. The 10 records contain 8 distinct dates: `2024-12-19`, `2025-12-18`, `2026-09-29` (2), `2026-11-06`, `2026-11-09`, `2026-11-25`, `2026-11-26`, and `2026-12-01` (2).
- Available board metadata includes title, expediente, procedure, original category, description, publication date, stable Gestiona document UUID, and preview-document URL. No end dates or attachment links were exposed in the board rows. The captured categories include `Anuncios` (6), `Empleo Público` (2), `Presupuesto` (1), and `Órganos de gobierno` (1); all were retained.

The general [Boletín Oficial de Cantabria](https://boc.cantabria.es/boces/) and the [state procurement platform](https://contrataciondelestado.es/) are useful municipal-publication links, but neither is a dedicated municipal board or municipal issue archive. Their general feeds are outside this capture. BOC notices replicated onto the municipal Gestiona board are captured there.

## Planning inventory

- Official municipal page: [https://meruelo.es/ayuntamiento/plan-general-de-ordenacion-urbana/](https://meruelo.es/ayuntamiento/plan-general-de-ordenacion-urbana/)
- The page returned HTTP 200 and links to 10 official planning PDFs under `https://meruelo.es/wp-content/uploads/2019/03/`, titled `NORMAS GENERALES`, `DESARROLLO DE LAS NORMAS SUBSIDIARIAS`, `NORMAS DE PROCEDIMIENTO`, `NORMAS DE PARCELACIÓN Y REPARCELACIÓN`, `NORMAS DE URBANIZACIÓN`, `RÉGIMEN GENERAL DE USOS`, `NORMAS GENERALES DE EDIFICACIÓN`, `NORMAS DE PROTECCIÓN`, `RÉGIMEN URBANÍSTICO DEL SUELO`, and `PROTECCIÓN DEL PATRIMONIO ARQUITECTÓNICO`.
- These are exposed planning documents, not a dated feed of individual planning decisions. The adapter keeps the normal projects output enabled as a document inventory, without inventing publication dates, coordinates, or geometry. Individual dates, expediente numbers, and attachments are not documented by the listing page. Licences and schedule remain disabled; missing-coordinate jitter is disabled.

## Validation and coverage

- Deterministic parser test covers official planning documents and excludes an external PDF link.
- Deterministic notice tests cover a non-urbanism employment notice and a two-page response through the shared reader.
- `python -m unittest municipio.test_meruelo`: 3 tests passed using `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`.
- Live local capture result: `status: ok`, 10 rows, 1 pagination request, `truncated: false`.

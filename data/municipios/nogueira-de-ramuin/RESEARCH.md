# Nogueira de Ramuín — research and capture

## Official notice sources

- Municipal electronic notice board: <https://nogueiraderamuin.sedelectronica.es/board/>. The Concello's official sede links to this Gestiona board (the sede landing page is <https://nogueiraderamuin.sedelectronica.es/info.0>). The shared `municipio.gestiona_board.read_board` reader is configured directly in the manifest; it follows the board's Wicket “Máis publicacións” requests and retains every listed row without category or date filters.
- The board's municipal exposure is the municipal notice source found. The Concello website also exposes a general [Normativa page](https://nogueiraderamuin.gal/Normativa.aspx) and current homepage documents at <https://nogueiraderamuin.gal/InicioDesktop.aspx?Idioma=1>. These are a legislation/document listing and front-page materials, not a separately paginated municipal notice-board archive. The official sede board remains the notice capture. The general [Boletín Oficial da Provincia de Ourense](https://www.bop.depourense.es/) and procurement services are separate provincial/service-wide feeds, not dedicated municipal boards, and are not ingested here.

## Live notice capture

Read-only capture on 2026-12-06 using `municipio.anuncios_runner.update` with `manifest._output_dir = evidence/`:

- Result: `status=ok`, 55 rows, 2 “more” clicks, `truncated=false` and `complete=true`.
- Three board pages were visited: the initial page and two Wicket AJAX continuation pages. The live reader reached the end of the exposed list.
- Original categories: 48 `Ordenanzas e regulamentos`, 4 `Urbanismo`, 3 `Bandos`. No subject filter was applied.
- The source explicitly supplied a publication date, title, procedure, category, description, expediente cell and document UUID for all 55 captured rows. Publication dates range from 2010-06-16 to 2014-04-03. Each row links to its official `preview-document/<UUID>` URL. No separate attachment links were exposed in the board rows.
- Captured JSONL and runner state are preserved under `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`; state records 55 rows and a complete capture.

## Planning and other datasets

- SIOTUGA, the Xunta de Galicia's official territorial planning system, lists INE 32052 as “Plan xeral de ordenación municipal”, dated 2001-11-13, with status “Planeamento xeral non adaptado á LOUG”: <https://siotuga.xunta.gal/siotuga/urb>. The adapter keeps this verified plan record in the normal projects output. The public SIOTUGA row has no project geometry, so coordinates are unset and `publication_ready` is false.
- There is no verified public municipal register of granted licences. Licences and schedule are disabled; missing-coordinate jitter is disabled.

## Validation

- Parser tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_nogueira_de_ramuin` — 2 tests passed. Coverage includes non-urbanism notices and multiple board pages, plus the SIOTUGA planning row parser.
- Live notice runner: 55 records captured successfully as described above.
- Live planning inventory: 1 verified plan row written to `evidence/proyectos.jsonl`.

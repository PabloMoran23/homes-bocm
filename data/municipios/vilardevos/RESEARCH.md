# Vilardevós: official publication sources

## Municipal notice board

- Primary source: [Vilardevós e-office notice board](https://vilardevos.sedelectronica.gal/board).
- It is publicly readable without authentication. The listing exposes all active rows in one HTML table. The live review on 2026-12-06 found 10 notices and no next-page control, load-more link, or notice archive on the board. The board was therefore read as one complete current snapshot.
- The rows expose document title, expediente, procedure, original category, description, publication date, and a public preview-document URL. Preview pages render PDFs through session-bound opaque URLs; a PDF URL returns 403 when reused outside its originating session. The capture keeps the stable public preview-document link and does not emit expiring attachment URLs.
- Live request results: the board page and all 10 preview pages returned successfully. The capture visited 1 listing page and 10 document previews; `clicks=0`, `rows=10`, `truncated=false`, `complete=true`. Publication dates range from 2026-01-22 through 2026-12-02. The full row-level metadata and links are in [`evidence/anuncios.jsonl`](../../../evidence/anuncios.jsonl), with state in [`evidence/anuncios_state.json`](../../../evidence/anuncios_state.json). Preserved source HTML is in [`evidence/source_pages/`](../../../evidence/source_pages/).
- The board currently has these source categories: `Anuncios`, `Bandos`, and `Emprego Público`. No category or date filters are used.
- The e-office navigation's “Arquivo” entry opens the procedure catalogue (`/dossier.1`) and its “Solicitude de Consulta de Fondos do Arquivo” service; it is not an announcement archive. No older-board archive was exposed from the public board page during this review.

## Other municipal publication pages

- The municipal [Actualidade archive](https://www.vilardevos.gal/actualidade/) and its [Bandos](https://www.vilardevos.gal/categoria/bandos/) and [Emprego](https://www.vilardevos.gal/categoria/emprego/) categories are official news pages. They contain news articles and some notices also published on the e-office board (for example, the biomass notice). They do not expose a distinct complete notice-board archive, so they are not treated as an additional board or gazette feed. They are useful discovery links for residents.
- The official municipal site's [contractor profile link](https://vilardevos.sedelectronica.gal/contractor-profile-list) is a separate procurement service, not a municipal notice board. The general [Boletín Oficial da Provincia de Ourense](https://bop.depourense.es/) and [Diario Oficial de Galicia](https://www.xunta.gal/diario-oficial-galicia) are general gazettes, not dedicated Vilardevós issue archives. They are outside this municipal capture. Where an item is also published to the municipal board, it is included there.
- The official municipality site is [vilardevos.gal](https://www.vilardevos.gal/); it links to the e-office and identifies its municipal contact details.

## Planning and licences

- No reliable, publicly accessible municipal planning feed with a list of planning instruments or project records was verified in the official pages reviewed. The manifest keeps `proyectos.enabled: false`; no planning projects or dates were inferred from individual notices.
- No public register of granted licences was verified. `licencias.enabled` remains false. Scheduling is disabled and missing-coordinate jitter is false.

## Validation and evidence

- Parser tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_vilardevos` — 3 tests passed. Coverage includes a non-urbanism bando and multiple board pages with deduplication.
- Live capture: `municipio.anuncios_runner.update` with the loaded manifest's `_output_dir` set to the workspace `evidence/` directory — 10 notices, complete snapshot.
- Evidence includes the raw board HTML, each of the ten public preview HTML pages, and the runner's JSONL/state output. Reads were anonymous and read-only.

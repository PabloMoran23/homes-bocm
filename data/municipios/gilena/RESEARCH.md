# Gilena: research and live capture

## Official notice sources

- **Full electronic notice board:** [https://gilena.sedelectronica.es/board/](https://gilena.sedelectronica.es/board/). The municipal sede identifies this page as “Tablón de anuncios”. The board is Gestiona, so `anuncios.enabled: true` and its official `board_url` are configured in the manifest; ingestion uses the shared `municipio.gestiona_board.read_board` reader. It returns all visible categories without a topic/date filter.
- **Sede landing page:** [https://gilena.sedelectronica.es/info.0](https://gilena.sedelectronica.es/info.0). This page displays a shorter featured list of the same board. The five entries on the full board include the three shown on the landing page, so it does not add a separate feed.
- The sede navigation item **Archivo** resolves to `https://gilena.sedelectronica.es/dossier.2`, a procedure catalog, not an archive of past notices. The board page exposes a search form but no historical archive link or further archive list. No separate Gilena notice board hosted by Diputación de Sevilla was found. The Diputación's generic electronic notice board is for the Diputación, and its general BOP search is a provincial gazette, not a dedicated Gilena board; neither was added as an independent feed.
- The municipal website links to the electronic sede. The BOP de Sevilla and BOJA publish some Gilena notices, including planning notices, but they are general provincial/autonomous gazettes rather than a dedicated Gilena board/archive. Their general feeds are outside this municipal capture. The BOP search is at [https://admbop.dipusevilla.es/publica/buscador-anuncios/](https://admbop.dipusevilla.es/publica/buscador-anuncios/); a BOJA planning example is [the 2022 initial approval of modification 14](https://www.juntadeandalucia.es/boja/2022/207/92). These links are useful for users, but no unrelated gazette records are represented as omissions from the municipal board.

## Live capture

Captured through `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/`, using the project Python environment, on 2026-12-05. The read completed successfully: **5 notices**, **1 board page/request**, **0 Wicket “Mostrar más” clicks**, `truncated: false` / `complete: true`. No access failure or parser cap occurred. The full board returned no continuation link.

Fields available from the board were document title, official preview-document URL/ID, expediente, procedure, category, description, and publication date. Publication dates are explicitly supplied and parsed as:

| Date | Title | Category | Expediente |
| --- | --- | --- | --- |
| 2026-12-02 | LISTADO DEFINITIVA ADMITIDOS PES 26 | Empleo Público | 213/2026 |
| 2026-10-19 | Subvención Área de Concertación - Diputación de Sevilla | Ayudas y Subvenciones | 254/2025 |
| 2026-06-29 | ANUNCIO RECIBOS IAE | Anuncios | 3/2026 |
| 2025-08-22 | Politica Calidad ED 00 Gilena | Anuncios | 254/2025 |
| 2025-01-07 | LISTA DEFINITIVA CANDIDATOS A JURADOS | Anuncios | 4/2025 |

The procedure is “Procedimiento Genérico” on all five. The board supplies descriptions for all five. Each row links to its official preview document; additional attachment URLs are not exposed in the board rows. The live JSONL and runner state are preserved in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

## Project and licence coverage

The sede catalogue offers an “Urbanismo y Vivienda” procedure area, but it is a catalogue of procedures rather than an inventory of published planning cases. Searches of the municipality's official web presence and the sede did not identify a reliable, current public planning feed or project inventory. The current notice board remains the source for planning notices when published, but that is not a separate project register. Therefore `proyectos.enabled: false`; no project feed was inferred from gazette search results. No public register of granted licences was verified, so `licencias.enabled: false`. Schedule capture is disabled and missing geocodes are not jittered.

## Regression test

`municipio/test_gilena.py` injects two deterministic Gestiona responses and verifies that the shared reader follows the continuation link, returns both pages, and preserves non-urbanism employment and normative notices. It passes with the specified local Python environment.

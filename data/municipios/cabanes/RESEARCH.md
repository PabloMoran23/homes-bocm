# Cabanes (Castellón, INE 12033)

## Official notice sources

- Municipal electronic notice board: <https://cabanes.sedelectronica.es/board/>. The municipality's [electronic-sede home](https://cabanes.sedelectronica.es/info.0) exposes a section titled “Tablón de anuncios” and links its recent items to this board. It is a Gestiona site, so the manifest enables the shared `municipio.gestiona_board` reader with this exact official URL.
- The live board exposes one current list. It showed no “Mostrar más”/pagination control, archive link, or separate historical notices page in the captured response. No archive was offered there to crawl. The shared reader found no next-page control (`clicks: 0`); the read was untruncated. This is coverage of the official current board, not a claim that expired notices are archived publicly.
- The sede home also lists “Archivo” and “Urbanismo y Vivienda”. Opening either unauthenticated link led to the sede's “Identificación electrónica” page, which states login is required. They did not expose a public notices archive/feed. The active public board remains the verified official alternative; private/authenticated material was not accessed. The municipal website's [Urbanismo page](https://www.cabanes.es/es/urbanismo/urbanismo) is a general page without a current project listing.
- The sede home links to the general BOP, DOGV and BOE; the BOP is a general provincial gazette, not a dedicated Cabanes mirror, so it is outside this municipal-board capture. The municipal profile's separate procurement link is also outside the board capture. Their links can help locate particular notices but are not omitted municipal board feeds.

## Live capture

Ran `municipio.anuncios_runner.update` with `manifest._output_dir` set to this directory on 2026-12-05 UTC. The runner read one board page (`GET /board/`) and returned **7 notices**, `clicks: 0`, `truncated: false`, `complete: true`. For source discovery, also visited `GET /info.0` (sede home), two home-page section links (“Archivo” and “Urbanismo y Vivienda”; both resolve to an identification-required page), and the municipal `/es/urbanismo/urbanismo` page. Raw board HTML is retained as `evidence/cabanes-board-page-1.html`, the sede home as `evidence/cabanes-sede-home.html`; runner output and state are `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The seven rows had explicit publication dates from **2026-11-03 through 2026-12-03**. Available metadata included title, document preview URL, expediente, procedure, board category, description and publication date. No end dates or direct attachment URLs were present in the board rows; document links resolve to the official `preview-document` records. The capture includes employment, budget, staff-template, council, auction and fire-plan notices, with no subject/date filtering. The two auction records are distinct notices/documents from the same expediente and are retained.

The official site currently lists notices in the board itself; no additional official exposed list or municipal archive was found. Notice pages and attachments are not fetched by the shared board reader; each record retains its official preview link. The board capture is live and non-empty, so this adapter is not blocked.

## Planning and licences

The municipal urban-planning page and the public sede home/board were checked for a reliable current register/feed of planning cases and their dates. The public planning page is a general page without a current project listing; the sede's “Urbanismo y Vivienda” link requires authentication. No dependable current project inventory was verified. Specific planning announcements appearing on the official board are included in the all-subject capture; this is not used as a separate project feed. Accordingly `proyectos.enabled: false`. No public register of granted licences was verified, so `licencias.enabled: false`.

## Regression test

`municipio/test_cabanes.py` injects a deterministic two-page Gestiona response, asserts that the continuation is requested, and confirms that a non-urbanism employment notice and a non-urbanism public notice are both retained. Run with:

```sh
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cabanes
```

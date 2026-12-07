# Pastriz — INE 50203

## Official sources and scope

Verified on 2026-12-06. The municipality links to its official [Sede Electrónica](https://pastriz.sedelectronica.es/) from the [municipal website](https://pastriz.org/). The sede homepage exposes a dedicated [Tablón de anuncios](https://pastriz.sedelectronica.es/board/), which is the configured source. It is a Gestiona board, so capture uses the shared `municipio.gestiona_board.read_board` reader with `anuncios.enabled: true` and the official board URL.

The official [Portal de transparencia](https://pastriz.sedelectronica.es/transparency) is reachable and presents information categories (including normative, economic, procurement, and urbanism information). It is not presented as an announcement list or archive; its links are not substituted for the notice board. The board page has no exposed archive link or older-issues control. It currently renders the complete active list without a “Mostrar más” control. No dedicated Pastriz archive/mirror hosted by the Diputación was found. The general [BOPZ](https://bop.dpz.es/) and [BOA](https://www.boa.aragon.es/) publish separate gazette notices, including notices that point back to Pastriz’s sede; they are general provincial/regional gazettes rather than a dedicated Pastriz board or issue archive, so they are not additional capture feeds. The municipal homepage also links to [Licitaciones Municipales](https://www.licitacionesmunicipales.com/), a separate procurement service; it is outside this municipal-board capture.

The municipal homepage’s news feed is general editorial news, not an official notice-board mirror. It was not included as a notice feed. No reliable municipal planning/project inventory was verified, so `proyectos.enabled` is false. No public register of granted licences was verified, so `licencias.enabled` is false. `schedule.enabled` remains false and `geocode.jitter_missing` remains false.

## Live capture

Ran `municipio.anuncios_runner.update` with `manifest._output_dir` set to the workspace `evidence/` directory. The live reader requested `https://pastriz.sedelectronica.es/board/` once and received HTTP 200. It visited one board page and made zero pagination/AJAX requests (`clicks: 0`); the page exposed no next-page control. The capture returned 12 records with `truncated: false` and `complete: true`. Raw output and state are preserved at `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The 12 notices span publication dates 2024-12-23 through 2026-12-04; all 12 have an explicit publication date. The listed fields include title, expediente, original procedure, original category, description, publication date, stable Gestiona document ID, and the official `preview-document` URL. The live list categories are: Anuncios (7), Presupuesto (3), Órganos de gobierno (1), and Empleo Público (1). Procedures and dates are preserved per row without filtering by subject. The board rows did not expose explicit end dates or separate attachment URLs; each record’s official preview link is retained. The capture is the current board snapshot, not a reconstruction of past notices removed from the board.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_pastriz` passes 3 tests. Tests cover manifest configuration, a non-urbanism fiscal notice, preservation of category/procedure/date, and following a second simulated Gestiona page while deduplicating by stable document ID.

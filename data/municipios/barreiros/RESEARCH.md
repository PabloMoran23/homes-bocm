# Barreiros municipal sources

## Notice capture

The official [municipal website](https://www.concellodebarreiros.gal/gl) links its “Taboleiro de anuncios” to the [official Gestiona board](https://barreiros.sedelectronica.es/board/). The manifest enables announcements at that board URL, so `municipio.gestiona_board.read_board` follows the board's Wicket pagination and retains every row without subject or category filtering. The live board page responded successfully on 2026-12-06. It exposed one page, no “Mostrar máis” continuation, and two notices; the shared reader reported `clicks=0`, `truncated=false`. No public board archive or separate official municipal mirror was linked or exposed from the reviewed official pages.

The live capture was run with `municipio.anuncios_runner.update` and `manifest._output_dir` set to the workspace `evidence/` directory. It wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`; `evidence/board_page_1.html` preserves the source board response. The run returned `status=ok`, `rows=2`, `complete=true`.

| Title | Publication date | Other source metadata |
| --- | --- | --- |
| ANUNCIO TERMALISMO SOCIAL 2027 | 2026-11-05 | expediente `681/2026`; category `Anuncios`; procedure `Procedemento Xenérico`; description `TERMALISMO SOCIAL IMSERSO`; official [document preview](https://barreiros.sedelectronica.es/preview-document/aeacc761-d0b6-4102-a8c5-52cb24c480d9) |
| LISTA CANDIDATOS XURADO0001 | 2025-01-01 | expediente `1271/2024`; category `Anuncios`; procedure `Procedemento Xenérico`; description `Lista definitiva candidatos a xurado 25-26`; official [document preview](https://barreiros.sedelectronica.es/preview-document/06b11402-6661-45dc-95fa-c21c9e4b276a) |

The source supplied the publication dates in its board rows. It exposed no separate attachment links in those rows. The notices include different subject matter, and none were removed by the capture.

## Other official pages reviewed

- [Urbanismo service page](https://www.concellodebarreiros.gal/gl/servizos/urbanismo): describes water/sewerage, licence and communication procedures, and links to the sede; it does not expose a project or planning inventory. There is therefore no verified planning feed to ingest. `proyectos.enabled` is `false`; licences are also disabled because no public register of granted licences was found.
- [Carpeta de documentos](https://www.concellodebarreiros.gal/gl/carpeta-de-documentos): a service-filtered municipal document collection, with documents such as school forms/regulations and facility documents. It is not presented as a notice board or public-notice archive, so it is not treated as an additional announcement source.
- The municipal navigation links to [Contratación](https://contrataciondelestado.es/), the separate procurement platform, and to [Plenos](https://videopleno-barreiros.deputacionlugo.org/), the meeting video service. These are useful municipal links but are not dedicated notice-board mirrors. The general [BOP Lugo](https://www.deputacionlugo.gal/servizos/bop) is also outside this municipal-board capture; no dedicated Barreiros issue archive was identified.

## Coverage and validation

The official online municipal board was accessible and the live capture was complete for the single page it exposed. No live capture gap was observed. This does not claim coverage of physical-only postings or the general provincial gazette. `licencias.enabled=false`, `schedule.enabled=false`, and `geocode.jitter_missing=false` are set as required. The exact INE code is `27005`, province `Lugo`, autonomous community `galicia`.

Deterministic adapter tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_barreiros` (2 tests passed). The tests exercise an employment notice and a second listing page through the shared reader.

# Quartell: research and capture

## Official notice sources

- [Seu Electrònica Quartell](https://quartell.sedelectronica.es/) is the municipality's official electronic office.
- [Tauler d'anuncis](https://quartell.sedelectronica.es/board/) is its official public Gestiona notice board. It lists notices across procedures and categories, so the shared Gestiona reader is configured for the whole board without filters.
- The board returned four active notices on 2026-12-06. It exposed one listing page, no “Mostrar más” pager, and no archive/history link. The shared reader completed the capture with 0 clicks and `truncated: false`.
- Each notice opens an official `preview-document` page. The four pages were accessible and contained embedded PDF previews. The capture preserves the official preview-document link in each record. Raw listing and notice pages are retained under `evidence/`.
- The board includes an urban-planning publication (the initial approval of PGOU modification 7), but there is no verified, separate current planning/projects inventory or archive. Therefore `proyectos.enabled` remains false; notices about planning remain in the all-subject announcement capture. Licences and schedule are disabled as requested.

## Live capture

Ran `municipio.anuncios_runner.update` with this manifest and `manifest._output_dir` set to `evidence/` on 2026-12-06. Result: `status: ok`, 4 rows, 0 pagination clicks, complete, and all 4 records marked pending classification. The source returned:

| Notice | Publication date | Procedure | Original category | File |
|---|---|---|---|---|
| ANUNCIO EXP APROBACIÓN INICIAL MODIFICACIÓN DE CRÉDITOS 22-2026 | 2026-11-23 | Modificacions Pressupostàries | Anuncis | 1104/2026 |
| Salut publica 2026 Quartell subvención | 2026-10-20 | Subvencions Sol·licitades a Una altra Administració | Anuncis | 115/2026 |
| anuncio docvmodificación puntual 7 PGOU | 2026-10-14 | Planejament General | Urbanisme | 936/2022 |
| _MODIFICACIÓN PUNTUAL N.º 7 DEL PLAN GENERAL DE ORDENACIÓN URBANA | 2026-10-14 | Planejament General | Urbanisme | 936/2022 |

Publication dates above are those explicitly shown by the board. No end dates were shown. The two PGOU entries have separate document IDs and links and were retained as separately published board records. No gap or failed page was observed in the live listing. Historical notices not exposed by the current board are outside what the public board page offered; no separate public archive was found.

## Other official publication channels

Quartell notices also appear in the [Boletín Oficial de la Provincia de Valencia](https://bop.dival.es/). That is the general provincial gazette, not a dedicated Quartell board or municipal issue archive, so it is not merged into this capture. Likewise, independent procurement services are not municipal-board sources. The PGOU record itself refers to publication in the DOGV, but the board is the municipal publication source captured here.

## Evidence and validation

- `evidence/board-page-1.html`: public board listing response.
- `evidence/documents/notice-1.html` through `notice-4.html`: public preview pages linked by the board.
- `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`: live capture output and state.
- `python -m unittest municipio.test_quartell`: 2 tests passed, including a non-urbanism notice and a two-page reader fixture.

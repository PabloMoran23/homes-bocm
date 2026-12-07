# Santa Bárbara de Casa: capture research

## Official notices

- Primary feed: [Gestiona notice board](https://santabarbaradecasa.sedelectronica.es/board/), linked from the [official electronic seat](https://santabarbaradecasa.sedelectronica.es/info.0). The board is publicly readable. The shared `municipio.gestiona_board.read_board` reader completed its live read on 2026-12-06: one HTML board page, zero “Mostrar más” requests, two notices, `truncated=false` / state `complete=true`.
- The board exposed no further-pages control or public archive control in this read. It represents the notices currently shown on the board; expired notices are not asserted to be included. The [municipal “Publicaciones oficiales” page](https://www.santabarbaradecasa.es/es/ayuntamiento/publicaciones-oficiales/) was checked but does not expose a notice index: its body is a privacy-policy text and it links no notice list. The [municipal press/news archive](https://www.santabarbaradecasa.es/es/ayuntamiento/sala-de-prensa/noticia-en-detalle/) is not presented as a notice board and was not treated as one.
- Public records captured, both in original category `Bandos` and procedure `Actividades o Cursos`, expediente `562/2026`:
  - “BANDO PROCESIÓN SANTA BÁRBARA DÍA 5 de diciembre 2026”, published 2026-12-01; description: “RECORRIDO PROCESIÓN DE SANTA BÁRBARA DÍA 5 DE DICIEMBRE DE 2026”. [Official document preview](https://santabarbaradecasa.sedelectronica.es/preview-document/3b8fdcb9-2605-4d4d-ac34-02d0476ee3fb).
  - “PROCESIÓN DICIEMBRE 2026 BAJADA”, published 2026-11-27; description: “PROCESIÓN BAJADA DE NUESTRA PATRONA SANTA BÁRBARA EL SÁBADO 28 DE NOVIEMBRE DE 2026”. [Official document preview](https://santabarbaradecasa.sedelectronica.es/preview-document/e0e02122-f661-4c6d-9c0a-b19b25c77cf8).
- The reader retains the official title, publication date, expediente, category, procedure, description, board host, stable Gestiona document ID, and preview URL. The live output is preserved at `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`, alongside the fetched source page `evidence/board.html`; new captures remain pending classification.
- The seat also links to the [Perfil del Contratante / PCSP](https://contrataciondelestado.es/). It is a separate procurement service, not a municipal notice-board mirror, and was not included. The [BOP de Huelva archive](https://diphuelva.es/servicios/bop) is the general provincial gazette, not a dedicated municipal issue archive, and was not included. The seat's “EDICTO DE COBRANZA 2026” mentions BOP Huelva issue 115 (2026-06-17); that provincial issue is outside this municipal capture.

## Planning output

- The municipal [P.G.O.U. page](https://www.santabarbaradecasa.es/es/areas-tematicas/urbanismo/pgou/) and the town-hosted [diligenced urban planning regulations PDF](https://www.santabarbaradecasa.es/export/sites/santabarbara/es/ayuntamiento/publicaciones-oficiales/.galleries/publicaciones-oficiales/pgou/02_NORMAS-URBANISTICAS-Y-ORDENANZAS-DILIGENCIADAS.pdf) identify a verifiable municipal PGOU. The definitive plan publication is also verifiable in the [Junta de Andalucía BOJA, issue 152/29 (2019)](https://www.juntadeandalucia.es/boja/2019/152/29).
- The adapter emits this plan as a separate normal project record, without inferred dates or geometry. The municipal PGOU page currently exposes no catalog of amendments or current planning case inventory. Project coverage is therefore limited to the verified general plan; this is not represented as a complete stream of planning notices. No project coordinates were found.

## Checks

- Public-read live capture: `evidence/anuncios_state.json` says `complete: true`, `rows: 2`, `clicks: 0`; `evidence/anuncios.jsonl` contains the two notices above.
- Deterministic unit tests cover an unrelated-to-urbanism bando and multiple board pages through the shared reader's Wicket pagination path.
- No reliable public archive of expired seat notices or separate municipal gazette was exposed during the checks. The capture is complete for the currently exposed Gestiona board list, not a historical archive.

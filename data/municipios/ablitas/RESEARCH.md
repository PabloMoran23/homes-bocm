# Ablitas municipal adapter research

## Official sources and scope

- **Official electronic notice board:** [https://ablitas.sedelectronica.es/board/](https://ablitas.sedelectronica.es/board/). The Ayuntamiento homepage links to this as “Tablón de anuncios / Publicaciones oficiales”. The host is Gestiona (`*.sedelectronica.es`), so the manifest enables notices and the shared `municipio.gestiona_board.read_board` reader is used. It reads the exposed current list and follows its Wicket “Mostrar más” control when present.
- **Municipal site entry point:** [https://ablitas.es/](https://ablitas.es/), with links to the notice board and the “Anuncios y noticias” section. News and activities are not a separate official notice gazette, so they are not merged into the legal notice capture.
- **Official municipal planning inventory:** [https://ablitas.es/normativa-municipal/](https://ablitas.es/normativa-municipal/). Its Plan General Municipal section exposes five distinct planning documents: the definitive text, the municipal planning document, information plans, ordering plans and the amendment notice for articles 53 and 54. These are retained in the normal projects output as a current document inventory. The source does not supply an explicit publication date for these file links or attach verifiable geometry; no dates or coordinates are inferred.
- **Transparency page:** [https://ablitas.es/transparencia/](https://ablitas.es/transparencia/), including the explicitly labelled “Anuncios publicados en el BON” links and historical transparency material. This is a selective page with links to individual general BON notices, not an Ablitas issue archive or a complete additional notice-board listing. The general [Boletín Oficial de Navarra](https://bon.navarra.es/) is outside this municipal capture. The transparency page remains useful for finding historical ordinances and municipal publications.
- The general procurement portal is not merged as it is a separate service. No dedicated municipal procurement issue archive was found.

## Live capture, 2026-12-06

The requested local run used `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/`.

- Board URL: `https://ablitas.sedelectronica.es/board/`
- Pages visited: 1 current-list page; 0 pagination clicks. No archive control or further-page control was exposed in the retrieved board HTML. The shared reader returned `truncated=false` and the runner state records `complete=true` for the exposed list.
- Notices captured: 3. All have stable Gestiona IDs and absolute preview-document URLs; all are retained as `clase: pendiente`.
- Source fields available: title, original category (`Anuncios`), procedure, expediente, description and explicit publication date. None of the three rows supplied a closing date or an attachment link as a separate field. Details:

| Title | Publication date | Procedure | Expediente | Other source metadata |
| --- | --- | --- | --- | --- |
| ABLITAS E006000-00018-2026 | 2026-11-24 | Certificados o Informes | 24/2026 | Description names acts of enforcement procedure dated 2026-11-23 |
| Aviso Impuestos 2º Sem 2026 | 2026-09-15 | Procedimiento Genérico | 53/2026 | Description: “Aviso Cobro 2º Semestre Urbana, Rústica y Comunal año 2026” |
| Lista definitiva de candidatos a jurado 2025-26 | 2024-12-27 | Procedimiento Genérico | 165/2024 | Description names the 2025–2026 biennium |

The tax notice is a non-urbanism notice and is included. The dates above are the dates displayed by the board, represented in ISO format. The board capture is complete for the list it exposes; it does not claim that the live board is a historical archive.

The planning inventory capture wrote 5 rows to `evidence/proyectos.jsonl`; it reports no explicit publication dates or coordinates. Licenses and schedules are disabled. The manifest uses INE code `31006`, province `Navarra`, community `navarra`, and `geocode.jitter_missing: false`.

## Local evidence and validation

- `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`: live shared-reader capture and run state.
- `evidence/ablitas-board-source.html`: saved board response.
- `evidence/ablitas-planning-index-source.html`: saved planning inventory response.
- `evidence/proyectos.jsonl`: live planning inventory capture.
- Parser tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_ablitas` (2 tests passed). Tests use fixed HTML and a deterministic injected two-page board response; no live network is used in the test suite.

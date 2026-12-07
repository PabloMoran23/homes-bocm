# A Bola (32014): public notices and planning coverage

## Official sources checked

- The complete current municipal notice list is the [A Bola electronic notice board](https://abola.sedelectronica.gal/board/), titled “Sede Electrónica de A Bola - Taboleiro de anuncios” and identifying its platform as Gestiona/espublico. The municipality's [official website](https://concelloabola.gal/) links to this sede. The configured reader loads the unfiltered board and follows its Wicket “Mostrar más” pagination; it does not filter titles, dates, procedures, or categories.
- The [municipal website's BOP category archive](https://concelloabola.gal/category/bop/) was checked as a useful reference. It contains municipal website posts about provincial-gazette notices and links to the general [Boletín Oficial da Provincia de Ourense](https://bop.depourense.es/). The BOP is a separate provincial gazette, not a dedicated A Bola issue archive or mirror of the municipal board, so it is not represented as a second municipal feed. The same website has general news and article categories, not another official notice-board endpoint.
- `/info.0`, linked from the municipal website's sede menu, redirected repeatedly during direct access. This did not prevent access to the board at `/board/`, which returned HTTP 200 and a valid current listing.

## Live capture

On 2026-12-06, `municipio.anuncios_runner.update` ran against the manifest with `manifest._output_dir` set to the workspace `evidence/` directory. The shared Gestiona reader visited the board's first page and followed zero “Mostrar más” requests. It returned 3 notices with `truncated=false`; the resulting state marks the capture complete. All three are preserved in `evidence/anuncios.jsonl`, and the reader state is in `evidence/anuncios_state.json`.

| Source title | Published | Original category | Procedure | File / expediente |
| --- | --- | --- | --- | --- |
| INSCRICIÓN DECORACION NADAL 2026 | 2026-11-11 | Anuncios | Procedemento Xenérico | 330/2026 |
| DECRETO 2026-0244 [Bando CONCURSO DECORACIÓN DE NADAL 2026] | 2026-11-10 | Bandos | Participación Cidadá e Consultas Populares | 245/2026 |
| DECRETO 2026-0247 [BASES REGULADORAS DO CONCURSO DE DECORACIÓN DE INSTALACIÓNS DO NADAL NOS NÚCLEOS DE POBOACIÓN DO CONCELLO DA BOLA] | 2026-11-10 | Anuncios | Procedemento Xenérico | 330/2026 |

Each notice has a stable Gestiona ID, a public preview-document URL, publication date, expediente, procedure, original category, and description where supplied. The live board supplied no end dates or attachment links beyond its preview-document URL. Captured source evidence is preserved as `evidence/board.html`, with the municipal home page and BOP category page as `evidence/municipal_site.html` and `evidence/municipal_bop_category.html`.

The source page showed three active notices and no archive or additional-page control. This is a complete read of the public active board as exposed on the capture date; it does not claim a historical notice archive. No live page was denied apart from the informational `/info.0` redirect loop.

## Planning and other feeds

No reliable public municipal planning inventory/feed was found in the official sources checked. The public website's general news and BOP posts are individual communications, not a verifiable current planning feed. Therefore `proyectos.enabled` is false. `licencias.enabled` and `schedule.enabled` are false, and no coordinates are inferred (`geocode.jitter_missing: false`). The general BOP and any separate procurement service are useful sources for other research but are not dedicated municipal notice-board mirrors and are outside this capture.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_a_bola` passes. The deterministic reader fixture includes a non-urbanism budget notice and a second page; the test verifies both pages, preserved source category/date, and complete pagination.

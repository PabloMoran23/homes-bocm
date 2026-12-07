# Valverde del Majano — INE 40216

## Official sources checked

- [Sede Electrónica](https://valverdedelmajano.sedelectronica.es/info.0) is linked from the [official municipal website](https://www.valverdedelmajano.com/). The Sede landing page exposes a section titled “Tablón de anuncios” with recent entries.
- [Official Gestiona notice board](https://valverdedelmajano.sedelectronica.es/board/) — live HTTP 200 on 2026-12-06. This is the municipality's formal public notice list. It exposes the complete current list directly and uses the Gestiona “Mostrar más” mechanism when more rows exist. No separate public archive/list was linked or exposed in the board page inspected. The current response had no “Mostrar más” link, so one page was visited and no pagination requests were needed.
- [Municipal news listing](https://www.valverdedelmajano.com/noticias.php) is a general municipal news feed, not a formal notice board or gazette. It is useful context but is not merged into the notice capture as if it were the official board.
- The Sede page links to the [municipal transparency portal](https://valverdedelmajano.sedelectronica.es/transparency) and the [State Public Procurement Platform](https://contrataciondelestado.es/wps/portal/!ut/p/b0/DcfBCkBAEADQr3Ee5SDKASeutrC3KYPJmp22Rfl63u2BhQms4M0bRvaC7v-8EKljOUqlsLJrvcSAESUSjGDB8tIozGYvqLv6JNXDyODNlL1Jmj91VYGeZ_0BcURtwg!!/). The board is captured without category or subject filtering. No separate official municipal planning-project register was verified. Procurement is a separate service and is not included as another feed.
- The municipal site reports the PGOU entered into force in 2009; its [municipal notice/news article](https://www.valverdedelmajano.com/noticia_det.php?id=1338) is dated 2009-12-07. This is a historical plan reference, not a current projects feed. The provincial BOP and regional BOCyL are general gazettes, not dedicated municipal archives, so they are not added as parallel feeds.

## Notice capture

The manifest configures the shared Gestiona reader with `anuncios.enabled: true` and the official board URL. The live capture was run with `municipio.anuncios_runner.update`; `manifest._output_dir` pointed to the workspace `evidence/` directory.

- Capture date: 2026-12-06.
- Pages visited: 1 initial board page; 0 pagination clicks.
- Rows returned: 2; `truncated: false`, `complete: true`.
- Evidence: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
- Both rows retain stable Gestiona IDs, official preview URLs, title, explicit publication date, expediente, procedure, original category, and description. No end date or separate attachment URL was exposed in the board rows.

Captured rows and source metadata:

| Title | Publication date | Expediente | Procedure | Original category | Description |
| --- | --- | --- | --- | --- | --- |
| PUBLICACION ANUNCIO BOP | 2026-11-11 | 758/2026 | Padrón Fiscal | Anuncios | APROBACION PADRON FISCAL SANEAMIENTO Y ABASTECIMIENTO 5º BIMESTRE 2026 PING |
| BANDO | 2026-10-30 | 757/2026 | Procedimiento Genérico | Anuncios | Bando matanzas |

These are all rows returned by the live current board. The capture makes no claim to a historical archive because none was exposed by the inspected board page. It does include notices of every subject on the board, including the non-urbanism fiscal notice and the bando.

## Planning, licences and other coverage

No reliable current municipal planning-project feed was verified. The PGOU article is a historical plan notice, and the board remains the source for current planning announcements if any are posted there. Accordingly, `proyectos.enabled` is false with the coverage reason in the manifest. No public register of granted licences was found; `licencias.enabled` is false. `schedule.enabled` and `geocode.jitter_missing` are also false.

The official BOP/BOCyL are useful for separately published legal notices, but their general provincial/regional gazette archives are outside this municipal-board capture. The board itself includes the municipality's BOP-related item above.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_valverde_del_majano` — 2 tests passed. Tests cover a non-urbanism notice and a two-page Gestiona response, including pagination completion.
- Live `anuncios_runner.update`: `status: ok`, 2 rows, 0 clicks, `truncated: false`.

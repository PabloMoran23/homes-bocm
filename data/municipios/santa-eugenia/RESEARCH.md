# Santa Eugènia — municipal source research

## Official notices

**Canonical source:** [Tauler d'anuncis de la Seu Electrònica](https://ajsantaeugenia.sedelectronica.es/board/) (Gestiona). The sede's [home page](https://ajsantaeugenia.sedelectronica.es/info.0) links to the same municipal board. Configure the shared Gestiona reader with `anuncios.enabled: true` and this board URL. The board is an all-category publication list, so no category, topic, or date filtering is applied.

The live board request on 2026-12-06 returned one page with six notices. It had no visible “Més publicacions”/more-results control, and the reader made zero AJAX pagination clicks; `truncated` was false. The public listing had no separate archive link or historical-list view. Its search form is part of the same board, not a separately exposed archive. The board currently exposes these original categories and publication dates:

Pages checked for the source inventory: the board URL above (one live capture page), the [sede home](https://ajsantaeugenia.sedelectronica.es/info.0), the [municipal home](https://ajsantaeugenia.net/ca), and the planning pages listed below. No further board page was exposed during the live read.

| Publication date | Original category | Title |
| --- | --- | --- |
| 2026-12-04 | Ajudes i Subvencions | DECRET 2026-0226 [Resolució PR/2026/392 - Actuació genèrica] |
| 2026-12-03 | Anuncis | DECRET 2026-0222 [Decret de la convocatòria] |
| 2026-11-17 | Anuncis | 053-SANTA EUGÈNIA |
| 2026-11-16 | Ocupació pública | anunci puntuacions totals definitives |
| 2026-11-11 | Urbanisme | 3829 publicació boib mesures extraordinàries |
| 2026-11-06 | Anuncis | DECRET 2026-0208 [Resolució PR/2026/356 - Actuació genèrica] |

The reader records the source document URL, title, explicit publication date, expediente, procedure, source category and description for each row. It does not expose a separate attachment list in the board row; the `url` is the official Gestiona `preview-document` page. No dates are inferred. All six captured rows remain pending classification.

The official [municipal website](https://ajsantaeugenia.net/ca) has a news feed, but it is a separate editorial “Actualitat informativa” list and does not present itself as the complete notice register; it is not merged as another board source. The [BOIB](https://www.caib.es/eboibfront/) is the general Balearic gazette, and the municipal [contracting/profile page](https://ajsantaeugenia.net/ca/contractes) is a procurement service; neither is a dedicated municipal notice-board archive, so neither is in the capture. They may be useful for other research.

## Planning and licences

The municipal site links [Instruments de planejament en tràmit](https://ajsantaeugenia.net/ca/arxius-i-documents/documentacio-municipal/instruments-de-planejament-en-tramit), which offers a single static [PDF](https://ajsantaeugenia.net/sites/cilma_santa_eugenia/files/2021-01/Instruments%20de%20planejament%20en%20TR%C3%80MIT.pdf). The document lists the Pla Especial de protecció dels BIC (subsequently adopted), a heritage catalogue and the adopted Normes Subsidiàries; it is not a current, updateable inventory of active planning cases. The separate [Normativa urbanística vigent](https://ajsantaeugenia.net/ca/urbanisme/normativa-urbanistica-vigent) page provides adopted plan documents. Therefore `proyectos.enabled: false`: no reliable current planning feed was verified, and the static plan documents are not treated as notice records. A current board notice categorized “Urbanisme” is still included in the notices capture.

No public register of granted works or activity licences was verified; `licencias.enabled: false`. `schedule.enabled` remains false and `geocode.jitter_missing` is false.

## Capture evidence

On 2026-12-06, `municipio.anuncios_runner.update` was run with the loaded manifest's `_output_dir` set to the workspace `evidence/` directory. Result: `status: ok`, 6 rows, 0 clicks, `truncated: false`; `evidence/anuncios_state.json` records `complete: true`. `evidence/anuncios.jsonl` preserves the six normalized source records and their board-document URLs. The live public board is therefore accessible and the current exposed list was captured without a reported gap. No historical archive was offered by the board during this check.

The parser tests use fixed HTML and a mocked two-page Wicket response, covering a non-urbanism notice and pagination without making network calls.

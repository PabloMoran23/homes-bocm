# l'Alqueria de la Comtessa: notice and planning sources

## Municipal notices

- Official municipal e-office: [https://lalqueriadelacomtessa.sedelectronica.es/info.0](https://lalqueriadelacomtessa.sedelectronica.es/info.0)
- Official notice board: [https://lalqueriadelacomtessa.sedelectronica.es/board/](https://lalqueriadelacomtessa.sedelectronica.es/board/)
- The board is a Gestiona site. The manifest enables announcements and points to the official `/board/` URL; `municipio.gestiona_board.read_board` reads the whole listing and follows its Wicket “Mostrar más” control when present.
- The board page returned HTTP 200 on 2026-12-06. One page was visited, with 2 notices and 0 paging clicks. The reader declared the snapshot complete because the page had no more-results control. No separate public historical archive or dedicated municipal mirror was linked from the pages checked. General BOP and DOGV issues were not treated as dedicated municipal announcement boards.
- Live capture output is preserved in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. It contains 2 rows. Both include stable Gestiona document IDs, absolute preview-document URLs, titles, explicitly published dates, expediente, original procedure and category, and descriptions. The dates available were 2026-10-14 and 2025-01-22. No end dates or attachment links were exposed in the board rows.
  - `ANUNCI TERMINI DE PRESENTACIO DE VOLUNTANTS VOT ESTRANGERS ELECCIONS MUNICIPALS 23 DE MAIG 2027` — category `Anuncis`, procedure `Eleccions`, expediente `3422/2026`, published 2026-10-14.
  - `LLISTAT DEFINITIU CANDIDATS A JURAT` — category `Edictes`, procedure `Genèric per Concurrència Competitiva`, expediente `57/2025`, published 2025-01-22.
- Municipal general pages visited: [https://www.lalqueriadelacomtessa.com/](https://www.lalqueriadelacomtessa.com/) and [https://www.lalqueriadelacomtessa.com/tramits-i-gestions.html](https://www.lalqueriadelacomtessa.com/tramits-i-gestions.html). These did not disclose an additional complete notice archive. This capture is the official e-office board snapshot, not an assertion that notices no longer exposed on the current board are retained there.

## Planning and other feeds

- The municipal homepage and official e-office information page were reviewed for a distinct, maintained planning inventory. No reliable public planning feed or register was verified. Therefore `proyectos.enabled` is false; the adapter explains the disabled coverage.
- The e-office advertises generic urban-planning license/authorization procedures, but these are application procedures, not a public register of granted licenses. `licencias.enabled` remains false.
- Municipal notices appearing in the [Valencia provincial gazette](https://bop.dival.es/) or [DOGV](https://dogv.gva.es/) are official gazette publications, but the general gazettes are outside the municipal-board capture scope unless a dedicated municipal issue archive is verified. Independent procurement services are likewise outside this capture.

## Validation

- `python -m unittest municipio.test_l_alqueria_de_la_comtessa` passes with the requested batch Python interpreter. Its deterministic fixture verifies that the shared reader follows a second page and retains a non-urban-planning notice.
- Live `municipio.anuncios_runner.update` with `manifest._output_dir = evidence/` returned `status: ok`, 2 rows, 0 clicks, `truncated: false`.

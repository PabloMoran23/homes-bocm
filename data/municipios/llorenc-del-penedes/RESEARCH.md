# Llorenç del Penedès: research and capture

Research snapshot and live capture: 2026-12-06. The municipality has INE code
`43074`, province Tarragona, and autonomous community Catalunya.

## Notice sources

| Official source | Use and live result |
| --- | --- |
| [Seu Electrònica Gestiona notice board](https://llorenc.eadministracio.cat/board/) | Primary active municipal board. The shared `municipio.gestiona_board.read_board` reader fetched its one exposed page: 8 notices, 0 pagination clicks, no truncation. Publication dates range from 2026-11-05 to 2026-12-05. All eight expose title, publication date, expediente, procedure, category and description. Seven have category `Anuncis`, one `Ordenances i reglaments`. Procedures present: `Subvencions Sol·licitades a Una altra Administració` (2), `Procediment Genèric` (1), `Elaboració i Aprovació del Pressupost` (1), `Modificacions Pressupostàries` (2), and `Disposicions Normatives` (2). Their official document preview URLs are retained in `url`. |
| [Seu-e municipal notice archive](https://seu-e.cat/ca/web/llorencdelpenedes/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) | Official municipal transparency mirror, `Font: Propi ens`. Its exposed historical table has 63 rows and no pagination controls. Publication dates range from 2016-12-19 to 2018-11-28. All rows expose titles; 42 include descriptions and 23 have direct edict/document links. The table has columns for withdrawal date, expediente, external source, keywords and origin entity, but no values were exposed in those columns. The mirror states its last update was 2018-11-29. Its records are unioned with the live board, deduplicated by stable record ID. The adapter calls the shared Gestiona reader for the live board and adds this archive table. |

The live capture wrote 71 notices (8 active board + 63 archived rows), with 71
unique IDs. Every captured row has an explicit publication date. There are no
withdrawal/end dates in the 63 archive records. The shared runner marked every
new notice `pendiente` for later classification. `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json` contain the capture; the state reports
`complete: true`, `clicks: 0`, and `truncated: false` for all pages exposed by
these two sources.

The Gestiona reader is configured for the official board URL in the manifest.
The adapter-backed merge is needed to include the Seu-e archive while continuing
to use the shared reader for Gestiona. Tests exercise a two-page Gestiona
capture and a non-urbanism employment notice from the archive.

## Planning and related links

| Official source | Use and live result |
| --- | --- |
| [Planejament urbanístic inventory](https://seu-e.cat/ca/web/llorencdelpenedes/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) | Dedicated municipal planning feed; one row captured. It documents the definitive approval of a POUM ordinance-use modification: approval 2017-11-22, publication 2018-01-22, with a linked PDF. This verified feed remains enabled in `proyectos`; the output has no verified geometry. |
| [Municipal news](https://llorenc.cat/noticies/) | Useful official news list. It is not a notice-board or gazette listing and was not treated as an additional publication feed. |
| [BOPT provincial gazette](https://aplicacions.dipta.cat/bopt/) | General provincial gazette; outside this municipal capture. Some old Seu-e archive rows link to individual official edicts there, and those links are retained as attachments. |
| [Contractor profile](https://contractaciopublica.gencat.cat/ecofin_pscp/AppJava/cap.pscp?reqCode=viewDetail&keyword=lloren%C3%A7+del+pened%C3%A8s&idCap=29843875&ambit=5&) | The seat links to this contractor profile service, separate from the notice board. A separate procurement service is outside scope; no tender feed was merged into the notice capture. |

The exposed legacy archive ends in 2018 and the live board exposes current
notices only. No broader historical archive for the current Gestiona board was
found, so historical coverage before and between the archive and active board
is limited to the rows actually published in the Seu-e table. The capture is
complete for the pages exposed during this run, not a claim that the active
board provides a complete all-time history. No other dedicated official
municipal board or issue archive was verified.

## Capture and test verification

- Visited pages: Gestiona board (1), Seu-e archive (1), planning inventory (1).
- Notice capture: 71 rows, 0 duplicate IDs, 0 failed pages, not truncated.
- Planning capture: 1 record, `publication_ready: false` because the source has
  no linked geometry.
- Tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_llorenc_del_penedes` (3 tests passed).

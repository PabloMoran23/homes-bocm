# Mancor de la Vall — INE 07034

Verified live on 2026-12-06. The public announcement capture uses the municipal
Gestiona board and the shared reader. It returned two notices and reported a
complete listing. The municipality also maintains a named official planning page
for the provisional approval of NNSS modification 3; that separate record is
kept in the ordinary projects feed. No public register of granted licences or
official works schedule was verified.

## Official announcement sources

- [Municipal electronic seat](https://mancordelavall.sedelectronica.es/info.0) —
  official seat linked by the municipal website. A direct HTTP request to this
  landing page looped through redirects during this review; the board endpoint
  itself was publicly readable.
- [Official municipal notice board](https://mancordelavall.sedelectronica.es/board/)
  — HTTP 200 on the live capture. This is the only dedicated public municipal
  notice board located. It is the Gestiona `Tauler d'anuncis` and exposes the
  whole current list with the shared reader's `Mostrar más` pagination when more
  entries exist. The live page had no more-results control: 0 pagination clicks,
  2 rows, `truncated: false`.
- [Municipal website](https://ajmancordelavall.net/ca) — HTTP 200 and links to the
  electronic seat/notice board. It also has general news and a documents/archive
  section. The documents index is an archive of municipal documents (including
  ordinances, budgets, contracts and planning files), not a dated archive of
  notice-board rows; no second dedicated board or public historical board archive
  was exposed there. General news articles were not treated as a full notice feed.
- The general [BOIB](https://www.caib.es/eboibfront/) publishes official municipal
  items, including planning notices. It is a general gazette, not a dedicated
  municipal board/archive, so it is outside this municipal capture. Independent
  procurement listings are likewise not included. These links are useful for
  research but are not gaps in coverage of the municipal board.

## Live board capture

Ran `municipio.anuncios_runner.update` with `manifest._output_dir` set to this
workspace's `evidence/` directory, using
`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`.
It returned `status: ok`, 2 rows, 0 clicks, `truncated: false`; the written state
has `complete: true`. Both records retain Gestiona's source, UUID, absolute
preview-document URL, title, expediente, procedure, category, description and
the board's explicit publication date. Attachments are linked via the official
preview-document URL exposed by each board row.

| Date published | Title | Procedure | File / expediente | Official document |
| --- | --- | --- | --- | --- |
| 2026-12-04 | ANUNCI RESULTAT PROVISIONAL. VALORACIÓ MÈRITS. | Seleccions de Personal i Provisions de Llocs de treball | 246/2026 | [Preview](https://mancordelavall.sedelectronica.es/preview-document/1b5e22c4-31dd-4126-b43d-4343a11d626a) |
| 2026-12-03 | Resolució de Batlia Aprovació Llistat Definitiu d'Admesos i Exclosos | Seleccions de Personal i Provisions de Llocs de treball | 165/2026 | [Preview](https://mancordelavall.sedelectronica.es/preview-document/363cd0f6-8f0e-46ae-93b3-f37ef6efa818) |

Both notices are non-urbanism employment announcements and remain `pendiente`
for downstream classification. The board capture is not subject-filtered.
Evidence is preserved in `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json`.

## Planning and other feeds

- [Municipal NNSS index](https://ajmancordelavall.net/ca/enlla%C3%A7os/normes-subsidiaries)
  links to the current NNSS (1992) and the [provisional approval page for
  modification 3](https://ajmancordelavall.net/ca/aprovacio-provisional-modificacio-puntual-num-3-de-les-nnss).
  The page and its listed source documents were read live. The adapter returns
  one planning record, with phase `aprobación provisional`; it has no asserted
  publication/approval date because the page gives attachment upload dates rather
  than a reliable date for the record. Six attachment links carry the explicit
  page date 2023-06-23 as `fecha_documento`.
- The official BOIB document [2026/61/1219232](https://www.caib.es/eboibfront/pdf/ca/2026/61/1219232)
  records an initial approval from the 2026-03-18 plenary session and publication
  on 2026-05-14; it is a useful general-gazette reference, not a dedicated feed.
- No reliable public licence-grant register or schedule feed was found. Licences
  and schedule are disabled. `geocode.jitter_missing` is false. The planning
  record has no verified geometry, so `publication_ready` is false.

## Validation and coverage

- `python -m unittest municipio.test_mancor_de_la_vall`: 3 tests passed. Tests
  validate the official planning-page parser, preserve a non-urbanism board
  notice, and simulate a two-page Gestiona response to confirm pagination and
  union of records.
- Live project-page extraction returned 1 planning record. Live announcement
  capture returned 2 records as described above.
- No access bypass, authenticated access, external write, deployment, database
  operation or GitHub operation was used. The board snapshot covers its public
  current listing; the site did not expose a dedicated historical board archive.

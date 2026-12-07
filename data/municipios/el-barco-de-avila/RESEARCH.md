# El Barco de Ávila — INE 05021

Verified live on 2026-12-06. The capture uses the municipal electronic seat's
Gestiona notice board and shared reader. The municipal site explicitly calls
that seat board the official place for edicts, announcements, agreements,
resolutions, communications and other general information.

## Official notices

- Official municipal notice-board description:
  https://aytobarcodeavila.net/index.php?Itemid=11&id=98&option=com_content&view=article
- Official Gestiona board:
  https://elbarcodeavila.sedelectronica.es/board/
- Official municipal home page, which links the board and shows the separate
  municipal news section “Anuncios y Edictos, Bandos y Comunicaciones e
  Información Tributaria”:
  https://aytobarcodeavila.net/
- The municipal tablón page sends readers to the electronic seat; the seat's
  live board showed three active rows and no “Mostrar más” control or archive
  link. One page was visited; the shared reader reported `clicks=0`,
  `truncated=false`, and 3 notices. The reader's complete flag is for the
  exposed current board. The seat does not expose a historical board archive.
- The municipal news section is a public municipal publication feed, but its
  homepage/article category is not identified by the municipality as the
  official notice board. It contains general news and activities as well as
  occasional notices, so it is not substituted for the official board or
  treated as an official notices archive.
- There is no separate dedicated Diputación mirror of the municipal board
  found. The Diputación de Ávila general BOP is a separate provincial gazette,
  outside this municipal capture. Useful link:
  https://www.diputacionavila.es/bops/
- The municipality's “Perfil del Contratante” is a separate procurement feed,
  not part of this board capture:
  https://aytobarcodeavila.net/index.php?Itemid=10&id=97&option=com_content&view=article

The live board records (all marked pending classification by the shared
pipeline) were:

| Title | Publication date | File/expediente | Category | Procedure | Description |
|---|---|---|---|---|---|
| PUBLICACIÓN BOP | 2026-11-17 | 540/2026 | Presupuesto | Modificaciones Presupuestarias | MODIFICACIÓN PRESUPUESTARIA 2/2026 |
| ANUNCIO | 2026-11-16 | 556/2026 | Anuncios | Procedimiento Genérico | APROBACIÓN BASES PARTICIPACIÓN MERCADO NAVIDEÑO 2026 |
| BANDO EXTRANJEROS ELECCIONES LOCALES 2027 | 2026-10-02 | 494/2026 | Bandos | Procedimiento Genérico | EXTRANJEROS QUE DESEEN EJERCER DERECHO A VOTO EN ELECCIONES LOCALES 2027 |

Each notice has a stable Gestiona document UUID, absolute preview-document URL,
the source's category and procedure, and its explicitly supplied publication
date. No end dates or attachments were exposed in the board rows. The live
capture was written to `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json`; state has `complete: true`, `rows: 3`.

## Planning output

The official municipal urban-planning index is a reliable published inventory:
https://aytobarcodeavila.net/index.php?Itemid=12&id=6&option=com_content&view=article

It identifies the current Normas Urbanísticas Municipales and links the
Modificación puntual nº 11, PEPCH2023, and an Estudio de Detalle for Hotel
Mirador de Gredos. The adapter emits those four index-level instruments in
normal project output with direct document URLs. The index does not state
approval/publication dates for these entries and does not provide verified
project geometry. Dates and coordinates are therefore null and
`publication_ready` is false. The documents should not be interpreted as a
complete feed of individual construction projects.

## Coverage limits and settings

- The current Gestiona exposure is captured in full, but the site exposes no
  historical tablón archive. Past notices no longer present on that board
  cannot be recovered from this source. The municipal news feed and general
  provincial BOP remain useful links, but neither was represented as a
  dedicated official mirror of the board.
- No reliable public register of granted licences was found;
  `licencias.enabled` is false.
- The municipality provides a planning inventory, but not a verified spatial
  project feed. Records remain without geometry and the publication check is
  false. `schedule.enabled` and `geocode.jitter_missing` are false.

## Validation and live capture

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_el_barco_de_avila` — 2 tests passed. Tests cover a non-urbanism notice, a two-page Gestiona response, and planning-index validation.
- Live `municipio.anuncios_runner.update` with `manifest._output_dir` set to the workspace `evidence/` directory — `status=ok`, 3 rows, 0 pagination clicks, not truncated.
- Live planning-index extraction — `status=ok`, 4 records, no invented dates or coordinates.

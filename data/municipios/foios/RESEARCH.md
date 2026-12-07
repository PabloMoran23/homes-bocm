# Foios — INE 46126

## Official sources

- Electronic headquarters and notice board: <https://foios.sedelectronica.es/board/>.
  This is the municipality's dedicated Gestiona board. The homepage identifies
  it as “Tauler d'anuncis”; the board response title is “Seu Electrònica Foios -
  Tauler d'anuncis”. The shared `municipio.gestiona_board` reader is configured
  with this exact URL. It returns active municipal notices from every displayed
  category and procedure, not only urbanism or employment.
- Headquarters/home and directory links: <https://foios.sedelectronica.es/info.0>.
  The municipal information page links the official headquarters and its board.
- General BOP de València: <https://bop.dival.es/>. The board contains municipal
  notice references and copies where posted. The general provincial gazette is
  a separate feed and is not included as a Foios municipal feed.
- The DOGV carries individual planning-publication notices, including the
  initial public information notice for modification 4 of the Foios PGOU:
  <https://dogv.gva.es/datos/2026/01/21/pdf/dogv_2026_10285_es.pdf>. This is an
  individual gazette publication, not a reliable municipality-wide planning
  inventory. No verified municipal planning feed was identified, so
  `proyectos.enabled` is false. The notice board is captured separately and in
  full, including planning notices that appear there.
- The municipality also links the Diputació de València and a contractor
  profile from the headquarters. These are unrelated provincial and procurement
  services; neither was found to be a dedicated municipal notice-board archive.

## Live capture

Captured via `municipio.anuncios_runner.update` with the manifest output
directory set to the supplied `evidence/` folder. The live read of
`https://foios.sedelectronica.es/board/` succeeded and returned 8 unique
notices, 0 “Mostrar más”/Wicket pagination requests, `truncated: false` and
`complete: true`. No public archive link or archive list was exposed from the
verified board page. Current list size is the active board only; historical or
expired notices not exposed by the headquarters are not claimed as captured.

All 8 source rows include a title, official preview-document URL, expediente,
procedure, category, description and explicit publication date. Publication
dates span 2021-10-07 through 2026-11-18 (ISO dates in the captured JSONL).
One non-urbanism example is `AU FOIOS 2030 PUBLICA_V2`, category `Ordenances i
reglaments`, procedure `Disposicions Normatives`, dated 2026-11-18. Other
categories include `Anuncis`; each source category and procedure is preserved.
The live board may change after capture; the raw HTML and normalized capture
are retained under `evidence/`.

## Coverage and validation

The eight notices are the complete response currently exposed by the official
active board. No additional municipal board, accessible public archive, or
dedicated municipal mirror was verified. The general BOP is useful for source
documents and republications but is outside the municipal-board capture scope.
The public profile of contractant is also a separate procurement service.

The tests cover all-row parsing and the shared reader's multi-page Wicket
behavior with two pages, including preservation of a non-urbanism row. Run:

```text
python -m unittest municipio.test_foios
```

Tests are deterministic and use synthetic, source-shaped HTML; the separate
live capture used the supplied project Python environment.

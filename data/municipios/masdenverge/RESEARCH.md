# Masdenverge: notice and planning sources

Capture reviewed on **2026-12-06**. All reads were anonymous and read-only.

## Municipal notices

The adapter returns the deduplicated union of these official municipal lists,
without filtering by topic or date:

1. **e-TAULER, active notices (RSS):**
   https://tauler.seu-e.cat/api/rss?ens=4307860009&locale=ca&page=1
   The RSS list returned 2 current notices. Their detail URLs and published
   dates are preserved. The public listing is also linked from the official
   [Seu-e Tauler d'edictes i anuncis page](https://seu-e.cat/ca/web/masdenverge/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis).
2. **e-TAULER public archive API:**
   https://tauler.seu-e.cat/api/edictes?page=1&ens=4307860009&locale=ca
   The API advertises 177 records over 18 pages. The capture visited all 18
   pages, but received 167 historic notices: pages 1–16 returned 10 each,
   page 17 returned 7, and page 18 returned 0. This leaves a **10-record
   discrepancy** against the API's advertised total. The reader sets
   `truncated=true` and `anuncios_state.complete=false`; it does not claim full
   archive coverage. Per-notice detail pages were read for 169 unique active
   and historic e-TAULER entries to retain document links and references.
3. **Municipal website news archive:**
   https://www.masdenverge.cat/noticies
   The linked pagination was followed through all 15 pages, yielding 145
   entries. The list supplies a published date for all 145 entries
   (2026-07-22 through 2026-12-03); 124 have a summary in the list view. All
   entries are retained, including general municipal and cultural items, as
   well as notices.
4. **Dedicated Seu-e document archive:**
   the official Tauler page above exposes 12 linked documents: 10 Seu-e
   document files and 2 individual Diputació de Tarragona BOPT edict files.
   Their titles and absolute source links are captured. The page does not
   document publication dates for these links.

The live `municipio.anuncios_runner.update` capture wrote 326 distinct rows to
`evidence/anuncios.jsonl`: 169 e-TAULER entries, 145 municipal website entries,
and 12 Seu-e archive document links. The runner reports `clicks=31`,
`truncated=true`, and `complete=false`. The captured e-TAULER publication dates
span 2017-02-03 to 2026-11-29. Of these, 126 have a source category and 161
have a source procedure. Categories include 73 “Publicació”, 14
“Comunicació”, 13 “Acord”, 10 “Altres”, 8 “Resolució”, 4 “Acta”, 2
“Notificació”, and 2 “Certificat”; 43 entries have no supplied category.
Original classification objects and procedure fields are preserved.
The web archive does not publish an original category field in its list view.

Evidence snapshots for the visited list pages and the active RSS are in
`evidence/source_snapshots/`; normalized live output and state are in
`evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

## Related official links outside this capture

- [Municipal virtual office](https://www.masdenverge.cat/tramits/oficina-virtual)
  links to the electronic seat and separately lists transparency, the
  contractor profile, personnel recruitment, and regulations.
- [Profile of the contracting authority](https://seu-e.cat/ca/web/masdenverge/govern-obert-i-transparencia/contractes-convenis-i-subvencions/relacio-de-contractes/licitacions-en-tramit-perfil-de-contractant)
  is a separate procurement service and is not included in the notice capture.
- The two BOPT edict files linked directly from the municipal Tauler archive
  are included above. The general provincial gazette is a separate feed and
  is not treated as an incomplete municipal board.

## Planning and other datasets

- **Verified planning source:**
  https://seu-e.cat/ca/web/masdenverge/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/normativa-d-urbanisme
  The municipal normative page links the current consolidated **Normes
  Subsidiàries de Planejament** PDF at
  https://seu-e.cat/documents/28355/0/Text%2Bref%C3%B3s%2BNormes%2BSubsidi%C3%A0ries%2BPlanejament%2BVIGENT%2Bacord%2BCTUTE%2B250614.pdf/bfa0d4b1-1bb5-44e2-84d0-f9efd3c5ad21.
  This supports the normal projects output as a current planning-instrument
  inventory. No project geometry or publication date is inferred.
- No reliable public register of granted licences or municipal execution
  schedule was verified. `licencias.enabled` and `schedule.enabled` remain
  false; `geocode.jitter_missing` is false.

## Validation and limitation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_masdenverge`
passes 3 tests, including a non-urbanism employment notice, RSS parsing, and a
two-page news archive crawl. Some official municipal/Seu-e hosts have an
incomplete public TLS certificate chain in this environment; their public
pages were read with certificate verification disabled. The e-TAULER historic
API's 10-record count mismatch remains unresolved and is the reason the live
capture is marked incomplete.

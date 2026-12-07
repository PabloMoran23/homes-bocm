# Torrelles de Llobregat — INE 08289

Verified live on 2026-12-07 using public read-only requests. The notice capture
is complete for the official AOC board and the two additional municipal public
employment lists described below. Records retain `clase: pendiente` for the
shared classification pipeline.

## Notice sources and capture

- Municipal [Anuncis / Edictes](https://www.torrelles.cat/ajuntament/anuncis-edictes?lang=ca)
  describes the Consorci AOC e-Tauler and links to it. Its `/url_etauler` link
  redirects to the official municipal board
  [https://tauler.seu-e.cat/inici?idEns=828960009](https://tauler.seu-e.cat/inici?idEns=828960009).
- The public e-Tauler API listing
  [https://tauler.seu-e.cat/api/edictes?ens=828960009&locale=ca&page=0&size=25&sort=dataPublicacioEfectiva%2Cdesc](https://tauler.seu-e.cat/api/edictes?ens=828960009&locale=ca&page=0&size=25&sort=dataPublicacioEfectiva%2Cdesc)
  exposed 352 notices, including `ACTIU` and `HISTORIC` records. All 15 pages
  (25 items per page, 14 pagination advances) were visited, followed by each
  notice detail endpoint for original classifications, dates, and document or
  diligence references. The date range explicitly present in the board fields
  is 2021-12-31 through 2026-11-26. Captured metadata includes title,
  description, publication and removal dates, source category and document
  procedure, status tags, and attachment links. 351 records exposed at least
  one document/diligence reference; one did not expose an attachment.
- The municipal [Convocatòries de selecció](https://www.torrelles.cat/ajuntament/oferta-publica-docupacio/convocatories-de-seleccio)
  archive is a second official public list. Its exposed pager linked to three
  pages; all three listing pages and 53 linked notice pages were visited. Those
  53 records retain their article descriptions, explicit dates mentioned in
  those descriptions as ISO `fechas_mencionadas`, and available municipal file
  links. The original source category is preserved.
- The municipal [Anuncis de l'Oferta Pública d'Ocupació](https://www.torrelles.cat/ajuntament/oferta-publica-docupacio/anuncis-de-loferta-publica-docupacio)
  archive listed 10 public notice documents. All titles and absolute document
  links are captured; its page gives no separate publication dates.
- The combined, de-duplicated live capture returned 415 records: 352 e-Tauler,
  53 selection-list entries, and 10 OPO archive documents. The date fields in
  e-Tauler are ISO dates. The municipal article descriptions contain explicit
  dates on 47 records; these are normalized in `fechas_mencionadas` without
  assigning them an unsupported publication-date meaning. 414 combined records
  expose attachment links. `anuncios_state.json` reports `complete: true`,
  `rows: 415`, and 14 e-Tauler pagination advances. No filters by subject,
  category, or date are applied.
- Useful separate official sources: the [BOPB](https://bop.diba.cat/) general
  provincial gazette and the [public procurement portal](https://contractaciopublica.cat/).
  They are not ingested as extra feeds: neither is the dedicated municipal
  notice board or a Torrelles-only gazette archive. BOPB links mentioned by
  individual municipal notices remain visible in their descriptions/documents.

## Planning feed

The municipal transparency section links to [Planejament urbanístic](https://seu-e.cat/ca/web/torrellesdellobregat/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic),
which identifies Generalitat's RPUC and MUC as official planning sources. The
RPUC [municipal query](https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html#/consulta/cercaPublic?reqCode=cerca&municipiSel=08289)
has a public JSON listing and detail API. The live project capture visited all
five result pages (42 records at 10 per page) and each public detail endpoint.
It yielded 42 records, of which 35 identify Torrelles as the primary municipality;
the other seven are regional/shared instruments returned by the dedicated
Torrelles query, so they remain in the source result set. Forty records expose
approval and publication dates; all 42 expose document metadata. The published
dates run from 1995-06-30 through 2025-08-13. RPUC supplied no verified geometry
in this extraction, so coordinates remain null and `publication_ready` is false.
The normal projects feed is enabled, independently from announcement capture.

## Coverage and validation

- No gaps, failed pages, repeated pages, or page caps occurred in the live
  announcement capture. The municipal announcements landing page points to
  e-Tauler; the two explicitly surfaced public-employment notice archives are
  included. The regular procurement service and general BOPB are outside this
  municipal-board capture.
- `proyectos.enabled` is true for the verified RPUC feed. `licencias.enabled`
  and `schedule.enabled` are false; `geocode.jitter_missing` is false.
- Evidence files are in
  `/home/pablo/.local/state/homes-luna-municipios/jobs/torrelles-de-llobregat/1/workspace/evidence/`:
  `anuncios.jsonl`, `anuncios_state.json`, and `proyectos.jsonl`.
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_torrelles_de_llobregat`
  passed 4 deterministic tests, including non-urbanism notices and pagination.
- Live `municipio.anuncios_runner.update` returned `status: ok`, 415 rows,
  `truncated: false`. Live RPUC project capture returned `status: ok`, 42 rows,
  `truncated: false`, `publication_ready: false`.

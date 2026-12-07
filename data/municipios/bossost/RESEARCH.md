# Bossòst — INE 25059

## Official notice sources

- [Municipal Ajuntament page](https://bossost.es/ajuntament/) — identifies the
  electronic office and e-Tauler.
- [Seu-e municipal notice-board page](https://seu-e.cat/ca/web/bossost/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis)
  — links directly to the dedicated [AOC e-TAULER for Bossòst](https://tauler.seu-e.cat/inici?idEns=2505950006).
- The linked AOC board is a dedicated municipal publication mirror, not a
  general provincial gazette. Its public API is `https://tauler.seu-e.cat/api/edictes`;
  it exposes unfiltered list pages, per-edict detail pages, signed evidence and
  public document-download links. No subject, category or date filters are used.
- [Older electronic-office page](https://bossost.eadministracio.cat/info.0) —
  search indexing exposed a separate `Tauler d'anuncis` and a notice dated
  October 29. On 2026-12-06 the host returned a redirect loop to the same URL
  (HTTP 302); no page contents could be read. The live municipal Ajuntament page
  links to Seu-e/AOC, which is the accessible official alternative. Since the
  older board might contain additional notices, the overall result is marked
  truncated until that source can be checked or confirmed retired.
- The CIDO municipal index and contracting profile are useful discovery links,
  but they are not included as feeds: the requested scope excludes the general
  provincial gazette and independent procurement service.

## Capture and coverage

The adapter reads the AOC e-TAULER archive through its public API. The list API
reports 235 edicts, page size 10, and 24 pages (page indexes 0–23). All 24 pages
were visited; each returned the expected records. For each edict, the capture
also read the detail response, signed evidence XML, and the exposed document
metadata. IDs combine the board/authority identity and source edict ID. Source
category/classification objects are preserved as published, without filtering.

Live capture via `municipio.anuncios_runner.update` on 2026-12-06:

- 235 records from the accessible e-TAULER; 23 pagination clicks after page 0.
- 4 source records marked `ACTIU`; 231 marked `HISTORIC`.
- Publication dates documented for 235/235 records, from `2016-06-28` to
  `2026-11-03`. Withdrawal dates documented for 231/235, from `2019-01-03` to
  `2026-11-29`. Dates come from the source API/evidence; none are inferred.
- Description, expediente and original file name are available for 235/235;
  all 235 expose a document. The document API returns time-limited signed
  download URLs; each record also includes the stable official document-info
  resolver URL. The per-edict detail URL remains the source URL.
- Original categories present include `Recursos Humans` (90), `Viau public`
  (23), `Miei Ambient` (11), `Edicte` (197), and other published categories.
  Counts overlap because one edict can carry multiple classifications.
- Overall `truncated` is true solely because the older `eadministracio.cat`
  board could not be read. The accessible AOC archive itself returned all pages
  and details successfully (235 records). No general BOP or procurement feed
  was treated as a missing municipal board.

The local output is in `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json`. The manifest disables the separate projects feed
because no reliable planning inventory was verified; announcements about
planning remain included in the all-subject notice capture. Licences and
scheduling are disabled, and missing geocodes are not jittered.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_bossost`
  — 2 tests passed, including a non-urbanism notice and multi-page traversal.
- Live `anuncios_runner.update` result: 235 rows, 23 pagination clicks, all 235
  pending classification, with the older-seat gap reflected by `truncated`.

# Castellví de Rosanes — source research

Research and live capture: 2026-12-06.

## Municipal notices

The municipal [Seu-e portal](https://seu-e.cat/ca/web/castellviderosanes) links its
official “Tauler d'edictes i anuncis” to the AOC e-TAULER for municipal entity
`806670005`: [public board](https://tauler.seu-e.cat/inici?idEns=806670005). The
board is a dedicated municipal publication mirror hosted by the Consorci AOC.
The API identifies the entity as Ajuntament de Castellví de Rosanes and reports
`amagarHistoric: false`, so the historic archive is exposed.

The board is a paginated React application. Its public list endpoint is
`https://tauler.seu-e.cat/api/edictes`; page requests use `page`, `size`, `sort`,
`ens`, and `locale`, with a JSON filter body. The API's `state=1` is active-only
(18 records on the capture date), and `state=2` is historic-only (697). The
reader requests `state=0`, which returns both states and applies no search,
subject/category, featured, or date filter. It follows pages 0 through 7 at 100
records per page and checks the API-reported total before declaring completion.
The public detail endpoint is
`https://tauler.seu-e.cat/api/edictes/{id_edicte}?ens=806670005&locale=ca`;
signed evidence is available at
`https://tauler.seu-e.cat/api/edictes/{id_edicte}/evidencia?ens=806670005`;
document and attachment metadata is linked through
`https://tauler.seu-e.cat/api/documents/{uuid}/info?ens=806670005`.

Live read-only capture used `municipio.anuncios_runner.update` with the
manifest output directory set to `evidence/`. It wrote `evidence/anuncios.jsonl`
and `evidence/anuncios_state.json` as capture evidence.

- 715 unique notices: 18 `ACTIU`, 697 `HISTORIC`.
- Eight list pages visited (pages 0–7); seven page transitions; all detail and
  evidence requests succeeded. `complete: true`, `truncated: false`.
- Publication dates are explicitly present on all 715 records and range from
  2018-01-17 through 2026-11-12. Expiration/withdrawal dates are present on 701;
  14 have no explicit end date.
- Original categories are preserved on 714 records, procedure classifications
  on 711, descriptions on all 715, expediente identifiers and evidence filenames
  on all 715. There are 981 official document/attachment links in the capture.
- The capture contains all subject areas exposed by the board, including
  non-urbanism matters such as elections, grants, staffing, budgets, and rules.

No partial coverage was observed during this read. A later API failure, changed
reported total, repeated page, missing page rows, or failed detail/evidence
request makes the adapter set `truncated: true`; a failed first list request is
reported by the runner as a failed capture rather than as an empty board.

## Other official pages and scope

The municipal site also has an [Avisos information page](https://www.castellviderosanes.cat/comunicacio/avisos),
which contains web news/service alerts rather than a separate official edict
board or gazette. It is not treated as an additional legal notice feed. The
municipality's [contracting profile](https://seu-e.cat/ca/web/castellviderosanes)
is a separate procurement service and is not included in this capture. The
[Barcelona provincial gazette](https://bop.diba.cat/) is the general provincial
gazette, not a dedicated Castellví municipal board or issue archive, so it is
outside this municipal capture.

## Planning and licences

The municipality's [urban planning transparency page](https://seu-e.cat/ca/web/castellviderosanes/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic)
links to the [Catalonia Planning Register search](https://dtes.gencat.cat/rpucportal/#/consulta/cerca)
and a static [consolidated PGOU](https://seu-e.cat/documents/4611063/0/Text%2Bref%C3%B3s%2Bdel%2BPGOU%2Bde%2BCastellv%C3%AD%2Bde%2BRosanes/dfe3cf13-5929-4a46-be7a-d109cceb9a28).
The register link is a general search, not a verified municipality-specific
current-project inventory or change feed; the PGOU is a consolidated plan, not
an active-project feed. `proyectos.enabled` is therefore false. The notice-board
capture still includes published urbanism notices. No public municipal licence
register was verified, so `licencias.enabled` is false.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_castellvi_de_rosanes`
passes all three deterministic tests, including a non-urbanism employment
notice and a synthetic two-page source response.

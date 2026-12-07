# Sant Vicenç de Torelló — INE 08265

Verified live on 2026-12-06. The notice capture combines both official municipal
boards and preserves historical AOC e-Tauler entries. New rows remain pending
classification. The planning output is a separate current-POUM record and has no
verified geometry.

## Official notice sources

- [Municipal notice-board page](https://www.santvicencdetorello.cat/201-ajuntament/informacio-oficial/tauler-danuncis)
  describes the Consorci AOC e-Tauler and links to the municipality's e-Tauler.
- [Municipal e-Tauler page](https://www.santvicencdetorello.cat/seu-electronica/e-tauler)
  links to the AOC board for entity `826520002`.
- [AOC e-Tauler](https://tauler.seu-e.cat/inici?idEns=826520002) is publicly
  readable. The board's list API exposes `totalPages`, current and historical
  entries, and published classifications. The adapter requests each page and
  each notice's public detail endpoint. It does not filter by date, subject,
  classification, or active/history state.
- [Gestiona board](https://santvicencdetorello.eadministracio.cat/board/) is a
  second official municipal listing. It is read using the shared Gestiona reader.

The general [Butlletí Oficial de la Província de Barcelona](https://bop.diba.cat/)
and the independent procurement profile are not included as feeds: neither is a
dedicated municipal board/archive for this capture. BOP references already
published as individual municipal board entries remain captured there.

## Capture and coverage

The live read-only run used `municipio.anuncios_runner.update` with the manifest
output directory set to `evidence/`. It completed with 547 rows and
`anuncios_state.complete: true`:

- AOC e-Tauler: 544 rows across 3 API list pages (`page=0..2`, page size 250);
  each row also had its public detail endpoint read. The archive included both
  `ACTIU` and `HISTORIC` source tags. Published dates ranged from 2018-09-18 to
  2026-11-27.
- Gestiona: 3 rows from its board page, zero “Mostrar més” requests. The shared
  reader confirmed there was no further page control in the returned listing.
- The union retains distinct documents from both boards. Stable IDs use the
  AOC entity and notice ID or the shared Gestiona source/document identity.
- Every row had an explicit title, source URL, description, publication date,
  and original category/classification. 537 rows had an explicit end date;
  544 had a document link. Fourteen retained a procedure/provenance value and
  three retained an expediente number where supplied by the source. Missing
  values remain absent; no dates were inferred.

No listing or detail page failed in the verified run. The AOC API reported 544
records and all 544 unique IDs were read across its three pages. The Gestiona
board showed only its three currently exposed notices; the AOC archive supplies
the longer historical municipal notice record. There is no separate BOPB issue
archive mirror linked as a dedicated municipal board.

## Planning, licences and schedule

- The municipal [POUM page](https://www.santvicencdetorello.cat/sant-vicenc/poum)
  identifies definitive approval on 2021-03-15 and links the official Generalitat
  [RPUC dossier 230710](https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/230710/documents).
  The adapter emits this as one separate planning record; it is not derived from
  the notice list. The source does not provide verified project geometry, so
  geometry stays null and `publication_ready` is false. This page is a current
  plan reference, not a complete list of ongoing planning amendments.
- `licencias.enabled` is false because no complete public granted-licence
  register was verified. `schedule.enabled` is false. Missing coordinates are
  not jittered.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sant_vicenc_de_torello`
  — 3 tests passed. Tests cover a non-urbanism employment notice, two-page
  pagination, source classification/date preservation, cross-board deduplication,
  and the POUM source check.
- Live announcement runner result: `status=ok`, 547 rows, 3 list pages,
  `truncated=false`.
- Live POUM source parsing returned the verified RPUC dossier ID `230710`.

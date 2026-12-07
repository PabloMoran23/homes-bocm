# Sant Martí de Tous — INE 08226

Verified live on 2026-12-06. The e-Tauler and its public historical archive were
read through the official AOC service. The Generalitat RPUC is the verified
planning source linked by the municipality; its nine returned records are kept
in the normal project output. Planning geometry is not available in the records.

## Official notices and gazettes

- [Municipal Tauler d'anuncis i edictes](https://www.tous.cat/96-ajuntament/informacio-oficial/tauler-danuncis-i-edictes?lang=ca)
  describes the AOC e-Tauler as the certified electronic publication service and
  links to the board.
- [e-Seu Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/santmartidetous/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis)
  links directly to the municipal AOC board, entity code `822640003`.
- [AOC e-Tauler](https://tauler.seu-e.cat/inici?idEns=822640003) is the live board
  used in the manifest. The older `tauler.seu.cat/inici.do?idens=822640003` link
  redirects to it. Its public API provides a paged active list and a separate
  historic list; the adapter requests state `1` and state `2`, without subject,
  category, text or date filters. The detail API exposes classifications and
  attachments. Public signed evidence at `/api/edictes/{id}/evidencia` provides
  certified file names and expediente where present.
- [Municipal CIDO search information](https://www.tous.cat/serveis-i-tramits/cercador-dinformacio-i-documentacio-oficials-cido)
  is a useful complementary link for active competitions, procurement and
  subsidies published in official gazettes. It is not a full notice-board or
  issue archive, so it is not merged into this capture; the town's e-Tauler is
  the all-subject municipal publication source. General BOPB feeds and separate
  procurement services are not represented as municipal-board omissions.

## Notice capture and coverage

The live `municipio.anuncios_runner.update` capture wrote to `evidence/` using
the required output override. It returned `status: ok`, 707 records and 29 list
pages: 1 active page (10 notices) and 28 archive pages (697 notices). Each row
has a stable ID containing the AOC entity and notice IDs. All 707 have title,
description, publication date, end date and source classifications. Original
classification concepts/categories/subcategories are retained; all records are
marked `pendiente` for subsequent shared-pipeline classification.

The publication dates span 2018-11-07 through 2026-12-04 and end dates span
2018-12-07 through 2027-06-30; both publication and end
dates are explicitly present in all 707 API rows. The detail endpoint was
available for 705 records; it returned HTTP 403 (`edicte-retirat`) for historic
IDs `179092` and `178903`, which remain visible in the archive list. Their
public signed evidence was accessible and yielded their file name and
expediente, but the inaccessible detail endpoint means their attachment lists
could not be read. The capture therefore correctly records `complete: false`
and `truncated: true`; no notice rows were omitted from the list pages. Every
row has a file name and expediente from signed evidence, and 705 have API
attachment links. No general provincial gazette or independent procurement
feed was counted as an omitted municipal notice source.

## Planning output

- [Municipal e-Seu planning page](https://seu-e.cat/ca/web/santmartidetous/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic)
  explicitly links the planning search to Generalitat RPUC and MUC. Its own
  local instrument table is empty, so the linked register is used.
- [Generalitat RPUC information](https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/)
  documents that the register provides current planning instruments across
  Catalonia and their documents. The municipality's RPUC query returned 9
  planning instruments affecting Sant Martí de Tous, including its POUM and two
  POUM amendments. The adapter fetched each record's detail and listed
  documents. Six have explicit approval dates and seven have publication dates.
  Dates are preserved only where supplied by RPUC. The nine records expose 1,774
  document links; none exposes verified geometry, so `publication_ready` is
  false and `lat`, `lon` and `geometry` remain null.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sant_marti_de_tous` — 3 tests pass, covering a non-urbanism notice, multi-page archive traversal, and RPUC date/document mapping.
- Live notice capture: `status: ok`, 707 rows, 29 list pages, truncated for two detail-endpoint access gaps documented above.
- Live RPUC `backfill_proyectos`: 9 rows from one results page, 1,774 listed documents, no verified geometry.

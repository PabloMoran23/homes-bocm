# Santa Eugènia de Berga — research

## Official notice sources

- The [municipal Anuncis / Edictes page](https://www.santaeugenia.cat/ajuntament/lajuntament-digital/anuncis-edictes?lang=ca) describes the AOC e-Tauler as its certified electronic edict publication service and links to it at `/url_etauler`.
- The link resolves to the dedicated [AOC e-Tauler for Santa Eugènia de Berga](https://tauler.seu-e.cat/inici?idEns=824600000) (entity `824600000`). The [municipal transparency mirror](https://seu-e.cat/ca/web/santaeugeniadeberga/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) links to the same municipal board.
- The board's public paged API is `https://tauler.seu-e.cat/api/edictes?ens=824600000&locale=ca&page=N&size=100&sort=dataPublicacioEfectiva%2Cdesc`. Pages include both `ACTIU` and `HISTORIC` records; the adapter follows `totalPages` and applies no date, category, or keyword filters. At research time the API reported 894 notices over 9 pages (page size 100; page 8 has 94). It returned all nine pages successfully.
- The board detail pattern is `https://tauler.seu-e.cat/detall?idEns=824600000&idEdicte={id}`. List items provide the stable edict identifier, title, description, publication and withdrawal dates, publication status, and original classifications. The detail pages expose documents and attachments. Individual dates are emitted in ISO format only when documented in the list response.
- The AOC RSS endpoint (`https://tauler.seu-e.cat/api/rss?ens=824600000`) exposes only its latest 14 items, so it is not used as the archive source. The paginated JSON endpoint is broader and reports a 894-item archive. The general BOPB and procurement services are not part of this dedicated municipal board capture.

## Capture and coverage

`municipio.anuncios_runner.update` was run with the manifest output directory set to `evidence/`. It read 894 records over 9 API pages (8 pagination transitions), completed without a failed page or pagination loop, and produced `anuncios.jsonl` and `anuncios_state.json` with `complete: true`. There are 14 active and 880 historic records. All records have source-provided publication and withdrawal dates, ranging from 2018-11-28 through 2026-12-03, original classifications, descriptions, status, and official detail links. The first page included non-urbanism notices (including an ordinance item); no subject filters were applied. Procedure/expediente fields are not supplied in the e-Tauler list response. Document links are available on individual detail pages but not in the paginated list response. There was no observed partial coverage in this capture.

The municipal [urbanism index](https://www.santaeugenia.cat/ajuntament/normativa/urbanisme/?lang=ca) links to the live municipal planning entries, including an initial modification of the subsidiary planning rules and urbanization projects. It also links citizens to the Generalitat's [RPUC](https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=loadSenseCriteris), the official planning registry. The normal projects output is enabled and reads the index's 10 municipal HTML entries separately from notices; dates and coordinates are left empty because the index page does not establish them. The POUM page represents an advance/planning-document collection, not an approved plan record. The municipal general ordinances page is a collection of current texts and historic BOPB/DOGC publications, not a complete notice list. Licenses and schedules are disabled.

## Useful related official links

- [Municipal electronic office](https://www.seu-e.cat/web/santaeugeniadeberga)
- [Municipal general ordinances](https://www.santaeugenia.cat/ajuntament/normativa/normativa--ordenances-generals?lang=ca)
- [BOPB](https://bop.diba.cat/) (general provincial gazette; outside this dedicated municipal board capture)

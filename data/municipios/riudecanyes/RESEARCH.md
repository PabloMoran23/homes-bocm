# Riudecanyes — notice board and planning source research

## Official notice sources

- The municipal [Seu electrònica](https://seu-e.cat/ca/web/riudecanyes) links to the official [Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/riudecanyes/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis). That page identifies the board as an AOC service and links to the dedicated municipal [e-TAULER](https://tauler.seu-e.cat/inici?idEns=4312700000).
- The e-TAULER public API lists the municipality's active and historical notices at `https://tauler.seu-e.cat/api/edictes?ens=4312700000`, paginated with `page=0..26`. Detail metadata is served by `https://tauler.seu-e.cat/api/edictes/{id}?ens=4312700000`. The [AOC e-TAULER service documentation](https://github.com/ConsorciAOC/e-TAULER) describes its public notice board; the [AOC public portal change note](https://www.aoc.cat/en/blog/2025/nou-etauler-5febrer/) states that eligible notices appear in the history after publication.
- The official municipal site's [El Bando](https://www.riudecanyes.cat/noticies/butlleti-dinformacio-municipal/) describes a periodic information/news bulletin, with issues from 2019 through February 2023. It is not presented as an edict board or statutory gazette. General municipal news is likewise not an official notice list. Both are useful contextual links, not additional notice feeds.
- The [BOPT](https://aplicacions.dipta.cat/bopt/) is a province-wide gazette. Its general search and issue archive are outside this municipal capture; there is no dedicated Riudecanyes BOPT mirror/archive identified. The municipal procurement profile is a separate procurement service and is also outside the notice-board scope.

## Live capture

Capture executed 2026-12-06 with `municipio.anuncios_runner.update`; `manifest._output_dir` pointed to `evidence/`.

- Source: `https://tauler.seu-e.cat/inici?idEns=4312700000` and the official paginated JSON API above.
- List pages visited: 27 (`currentPage` 0 through 26; 267 records total). Detail requests attempted: 267.
- Notices written to `evidence/anuncios.jsonl`: 267, deduplicated by the stable e-TAULER notice ID. `anuncios_state.json` records `rows: 267`, `clicks: 27`, `complete: false`.
- Metadata available: all 267 records have publication dates (2016-09-20 through 2026-12-04) and original classifications. 216 have an explicit end date (2018-12-05 through 2026-12-24). The API classifies 195 as `Publicació / Anunci`, 22 as `Publicació / Edicte`, 31 as `Publicació` without subtype, 6 as `Acta`, 3 as `Comunicació / Comunicat`, 2 as `Resolució / Decret`, and 1 as `Notificació`. Original classification and source tags are retained. The API detail returns document UUIDs for 266 records; it exposed no separate attachment URLs or `adjunts` for the successful details.
- Non-urbanism coverage is confirmed by the captured employment notice [Resultats entrevista...Mestre/a de llar d'infants](https://tauler.seu-e.cat/detall?idEns=4312700000&idEdicte=620422), published 2026-04-01. No categories, keywords, or dates are used to filter the source list.
- Partial coverage: detail endpoint `https://tauler.seu-e.cat/api/edictes/180121?ens=4312700000` returns HTTP 403 with `edicte-retirat` / “no és visible”. Its listing record remains in the output with its list-page title, date, and classification. The reader sets `truncated: true` because the official service denies that detail record. The notice detail is `https://tauler.seu-e.cat/detall?idEns=4312700000&idEdicte=180121`.

## Planning output

The municipal [Planejament urbanístic page](https://seu-e.cat/ca/web/riudecanyes/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) directly links to the Generalitat's [RPUC Riudecanyes search](https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=43127) and [Mapa urbanístic de Catalunya](http://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=43127&set-locale=ca). The Generalitat identifies the RPUC as its online register of in-force plans and instruments. The official MUC dataset identifies Riudecanyes' current POUM as 2006 / 023277 / T. The adapter keeps this planning record in normal project output separately from notices; no project geometry or publication date is inferred. This is a verified regulatory planning source, not a feed of individual project geometries.

Licences and schedules remain disabled, and missing geocodes are not jittered.

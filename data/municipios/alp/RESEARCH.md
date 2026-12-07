# Alp: municipal notices and planning research

Research and live capture: 2026-12-06.

## Official notice sources

- [AOC e-TAULER for Alp](https://tauler.seu-e.cat/inici?idEns=1700620002) is the municipality's official electronic notice board. The Alp municipal site links to it from [Tauler d'anuncis](https://alp2500.cat/seu-electronica/tauler-anuncis/), and the [seu-e.cat transparency page](https://seu-e.cat/ca/web/alp/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) identifies the service as AOC etauler. The reader calls its public list API without category, text, date, or status filters (`state=0`) and follows the API's reported `totalPages`.
- The [municipal Edictes page](https://alp2500.cat/seu-electronica/edictes/) is a dedicated mirror of Alp's notices in the BOP Girona and also exposes a separate Alp-hosted 2017 edict PDF. The page currently exposes 10 BOP PDF entries and that one municipal PDF. No pagination control or further page link was present on the page. Three BOP entries matched AOC notices and their BOP links were attached to those records; the remaining seven BOP entries and the Alp-hosted 2017 edict were added to the union.

The general [BOP Girona](https://ssl4.ddgi.cat/bopV1/) and the separate [contractor profile](https://alp2500.cat/seu-electronica/) are useful official links, but are not independent municipal notice boards to add to this capture. Only the Alp-specific BOP mirror was included. No subject filtering was applied: employment notices and other non-planning items remain in the capture.

## Capture evidence

The required `municipio.anuncios_runner.update` live capture used `manifest._output_dir = evidence/`. It requested the AOC landing page, then list pages 0–5 (`size=100`, all 547 notices reported), and fetched notice detail/evidence and available document information endpoints. It also read the municipal Edictes page. The runner wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`; rows retain the source list/detail JSON and available evidence metadata.

The final capture contains 555 notices: 547 AOC board notices, seven distinct Alp BOP mirror notices, and one Alp-hosted 2017 edict. Three repeated BOP notices were merged into the matching AOC rows, with their BOP links retained as additional sources. The AOC list dates documented at capture span 2018-11-08 through 2026-12-04. Of the 547 AOC notices, 547 have a listed publication date and description, 510 have a listed withdrawal date, 546 have classifications, 489 have procedure/subcategory text, and 545 expose expediente and filename evidence. BOP mirror entries expose issue/year and notice number in their PDF URLs, but no publication date or expediente on the mirror page; dates were left empty. The Alp-hosted archive title explicitly preserves `23/10/2017`, but no publication-date meaning was inferred from that title.

Partial coverage is recorded in `anuncios_state.json` (`complete: false`, `clicks: 6`). All six AOC list pages were read. Two historic notice detail/evidence lookups did not complete: notice `1700620002_206825` has a reachable detail but the evidence endpoint returned HTTP 500, and notice `1700620002_1661` has a list entry and evidence but its detail endpoint reports the edict is no longer visible (HTTP 403). Both list records remain captured; this accounts for the partial marker and leaves their unavailable detail fields empty. The public listing itself returned 547 notices and was paginated through its reported end.

## Planning output

The official municipal [Planejament page](https://alp2500.cat/lajuntament/urbanisme/planejament/) links Alp's Pla Intermunicipal de la Cerdanya record in the [RPUC](https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/222563/documents) and the POUM's initial-approval materials in [seu-e.cat](https://seu-e.cat/ca/web/alp/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/aprovacio-inicial-poum-197). `evidence/proyectos.jsonl` contains the verified planning inventory record. No geometry or dates are inferred. `licencias.enabled`, `schedule.enabled`, and `geocode.jitter_missing` remain false.

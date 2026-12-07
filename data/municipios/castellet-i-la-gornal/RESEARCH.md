# Castellet i la Gornal — research and capture notes

## Official announcement sources

- The [municipal Anuncis / Edictes page](https://www.castelletilagornal.cat/ajuntament/anuncis-edictes) identifies the Consorci AOC e-Tauler as the certified electronic edict service and links to it. Its public entry is [e-Tauler for entity 805810007](https://tauler.seu-e.cat/inici?idEns=805810007).
- The [Seu-e transparency page for Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/castelletilagornal/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) links to the same AOC board, so it is a mirror/navigation path rather than a second dataset. Captured each notice once from the AOC feed.
- The e-Tauler public JSON interface is `https://tauler.seu-e.cat/api/edictes` (paged POST, `ens=805810007`, `state=0`, which includes active and historic notices) plus `/api/edictes/{id}?ens=805810007&locale=ca` for notice detail. Document UUIDs are exposed as public `/api/documents/{uuid}/info?ens=805810007` links. The individual notice detail pages use absolute `https://tauler.seu-e.cat/detall?idEns=805810007&idEdicte=…` URLs.
- The board is unfiltered by subject or date. No general BOPB issue feed or independent procurement feed was added; neither is this municipality's dedicated board.

## Live capture

The requested local capture ran through `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`. It wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

- The API reported 18 pages. The capture visited pages 0–17 (17 page advances), returned 447 distinct notice IDs, and retained every result as pending classification.
- Source metadata present in the capture: publication date on 447/447 records (`2018-10-25` through `2026-11-25`); end/withdrawal date on 444/447 (`2018-12-05` through `2026-12-16`); category on 430/447; original document procedure on 439/447; description on 447/447; expediente extracted from source title/description on 64/447; public attachment/document links on 445/447.
- The board list reports 443 `HISTORIC`, two `ACTIU`, and two `NO_VISIBLE` records. Two detail requests (`805810007_1644` and `176954`) return HTTP 403 with the official API error `edicte-retirat` (“not visible”). Their list metadata is retained, but their unavailable detail/attachments cannot be captured. The runner state is therefore `complete: false` / the adapter returns `truncated: true`.
- Categories are preserved from the authority's original “Matèries” classification, including (counts): Govern 88, Població 74, Recursos Econòmics 71, Recursos Humans 48, Via pública 40, Medi Ambient 32, Béns i Patrimoni 30, Ordenances i reglaments 16, Urbanisme 11, Sanitat 6, Subvencions i ajuts 5, Ensenyament 5, Serveis Socials 1, Demarcació territorial 1, Trànsit 1, Expropiacions 1; 17 list entries have no Matèries category. Other source classification groups and subcategories are retained verbatim in `clasificaciones_originales`.

## Planning and other feeds

The municipal [Urbanisme page](https://www.castelletilagornal.cat/ajuntament/normativa/urbanisme) links the current Pla d'ordenació urbanística municipal (POUM) to the official [RPUC plan document](http://ptop.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=veureDocument&codintExp=213055&fromPage=loadAvancada). This is a verified planning feed, so `proyectos.enabled` remains true and the adapter writes the plan as a project record. The source page does not document a publication date or project geometry; those values are left empty and `publication_ready` is false. No public licensing register or municipal schedule was verified (`licencias.enabled: false`, `schedule.enabled: false`). Missing geocodes are not jittered.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_castellet_i_la_gornal` passes three tests, including non-urbanism coverage, pagination, stable deduplication, and cap truncation. The live board produced notices, but its two API-denied detail pages mean this capture remains explicitly partial.

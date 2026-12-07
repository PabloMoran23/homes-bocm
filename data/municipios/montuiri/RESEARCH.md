# Montuïri municipal capture research

## Official notice sources

- [Seu Electrònica Montuïri: Tauler d'anuncis](https://montuiri.eadministracio.cat/board/) is the current public e-Notice Board, hosted on the municipality's official Gestiona site. The adapter uses the shared Gestiona reader and preserves its notice UUID, preview URL, publication date, end date when present, expediente, title, description, original category, and procedure.
- [Ajuntament de Montuïri: Tauler d'anuncis archive](https://ajmontuiri.net/ca/sections/tauler-danuncis?field_section_target_id=272&page=0) is a separate official municipal archive. Its Drupal pager advertises every page, and the adapter follows those links to the end and opens each notice page for details and attached files. It does not filter by topic or date. The archive's section category is recorded as `Tauler d'anuncis`; no separate procedure is published in the archive listing.
- The archive is in Catalan and currently returns seven pages (`page=0` through `page=6`). The checked archive rows document dates from `2012-09-01` through `2026-11-27`; the parser leaves a date empty when no valid explicit date is present.

The public [municipal contracts page](https://ajmontuiri.net/ca/contractes) is a separate contracts list, not a notice board or a dedicated municipal issue archive; it is therefore not treated as an additional board source. The [BOIB](https://www.caib.es/eboibfront/) is the general regional gazette, not a dedicated Montuïri mirror, so it is outside this municipal-board capture. These can be useful for separate research; their omission does not make the municipal boards incomplete.

## Other municipal output

The municipality publishes a verifiable planning item at [Aprovació inicial del Pla General de Montuïri](https://ajmontuiri.net/ca/noticies/aprovacio-inicial-del-pla-general-de-montuiri), dated `2025-08-04`, with ten linked plan documents. `proyectos.enabled` remains true and the adapter records that published item without inferring an agreement date or geometry. `licencias.enabled` and `schedule.enabled` remain false; no public permit register or official schedule feed was verified. `geocode.jitter_missing` is false.

## Live capture evidence

Ran `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/` on `2026-12-05`. The capture returned `status=ok`, `47` notices, and `truncated=false` (`complete=true` in `evidence/anuncios_state.json`). The adapter read all seven archive pages (`38` archive notices) and all nine current Gestiona notices. The reader reports six clicks because the archive's initial page is not counted as a click. The union contains 47 records; all are marked `clase=pendiente` for subsequent shared-pipeline classification.

All 47 captured notices have an explicit publication date. None provides a separate end date. The Gestiona board supplies the original categories (`Anuncis` for eight notices and `Òrgans de govern` for one) and procedure for all nine. The archive supplies its `Tauler d'anuncis` section and descriptions; individual detail pages supply descriptions and attachments where available. Rows use source-specific stable IDs and retain source URLs; attached official documents are retained as absolute URLs. No page or detail request failed during this capture.

The live output and state are preserved in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. There is no known partial coverage in the two municipal boards. The general gazette and separate contracts list noted above are outside this board scope.

# Pepino, Toledo — source research

## Official notice sources

The municipal website links its **Tablón de Anuncios** from the site navigation. Its public archive is [category/tablon](https://ayto-pepino.com/category/tablon/), with a second page at [category/tablon/page/2](https://ayto-pepino.com/category/tablon/page/2/). The notice detail pages contain the publication text and, where provided, attached files. The archive had 10 entries on each page. Page 3 returned 404 during discovery; page 2 exposed no next-page link, so page 2 is the end of the published archive.

The official site also exposes a separate [Convocatorias archive](https://ayto-pepino.com/category/convocatorias/) for calls. It has 10 entries on page 1 and 5 on [page 2](https://ayto-pepino.com/category/convocatorias/page/2/). It is included because it is a dedicated municipal list of public calls. The two archives share some posts; the adapter unions them by official permalink.

The older [Tablón de Anuncios page](https://ayto-pepino.com/tablon-de-anuncios/) is a featured-card display, not a separate paginated archive. Its links lead to the same municipal posts. The [Sede Electrónica](https://pepino.sede-virtual.es/) responds with the public Adminia application shell (HTTP 200), but it exposes no readable notice list or archive in the unauthenticated page. The current municipal website's public archives are the verified alternative. A general [BOP Toledo](https://bop.diputoledo.es/) search and the separately linked procurement profile/service are outside this municipal capture; neither is represented as a municipal notice-board omission.

## Capture

The live run used `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/`.

- **Result:** 29 unique notices, `complete: true`, `truncated: false`.
- **Lists/pages:** Tablón 20 rows over 2 pages; Convocatorias 15 rows over 2 pages; 6 duplicate posts across lists; 4 archive pages visited; 29 notice detail pages read.
- **Dates:** publication dates are taken from the official WordPress date-archive links. All 29 captured records expose a full date, spanning 2020-04-06 through 2026-11-19. No end dates or expediente identifiers were present in the archive metadata, so those fields remain empty.
- **Other metadata:** 28 records have readable detail text; 26 records expose one or more attachment links (33 links total). Category provenance is retained for each record.
- **Coverage check:** all page requests and detail requests succeeded, no loop or page cap was hit, and pagination terminates on both lists. The capture includes employment, planning, notices and other categories without keyword/date filtering.

The capture output is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. Raw HTML snapshots of all four archive pages and the sede shell are preserved in `evidence/source_pages/`; `evidence/source_evidence.json` records their URLs, HTTP statuses and row counts. The adapter's regression test verifies a multi-page read and retains a non-urbanism notice.

## Other exposed municipal pages and coverage

- [Urbanismo](https://ayto-pepino.com/urbanismo-2/) contains plan/map sheets but did not expose a reliable inventory of individual planning applications or publication notices. There is therefore no verified planning feed for normal project output; `proyectos.enabled` is false with that reason. No dates, project records or coordinates are inferred from the map library.
- [Ordenanzas](https://ayto-pepino.com/ordenanzas/) is a library of ordinance documents and associated downloadable files, rather than a paginated notice/edict archive. Normative notices appearing in the Tablón/Convocatorias lists are captured there. The static document library is not treated as a stream of notice events.
- [Perfil del Contratante](https://ayto-pepino.com/perfil-del-contratante/) and its procurement records are a separate procurement feed, outside this municipal board capture. General provincial gazette records are likewise not included.
- No reliable public licence register was found. Licences and schedule remain disabled; missing geocodes are not jittered.

## Reproduction

Use `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_pepino -v`. The test uses fixed HTML and mocked HTTP responses; it has no network dependency.

# Cabra del Camp — INE 43036

Verified live on 2026-12-06. The municipality's official notice board is the
AOC e-TAULER. Its full historic listing is public through the read-only JSON API.
The legacy municipal site also exposes two archived publication lists, included
  as a union with the e-TAULER capture.

## Notice sources and capture

- [Official municipal e-TAULER](https://tauler.seu-e.cat/inici?idEns=4303630008) —
  linked from the [municipal Seu-e board page](https://seu-e.cat/ca/web/cabradelcamp/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis).
  The AOC API reported 200 notices over 8 pages; all 200 detail responses were
  read. All 200 have explicit publication dates (2018-06-12 through 2026-10-21),
  198 have a removal date, 200 descriptions, 200 source classifications, 59
  procedures, and 12 expediente identifiers. The notices include non-urbanism
  categories such as personnel and general administration. 397 document links
  were exposed across 200 notices.
- [Legacy municipal Informació Pública archive](https://cabra.altanet.org/ajuntament/informacio-publica)
  and [archive for the NNSS planning modification](https://cabra.altanet.org/ajuntament/informacio-publica-mp-nnss-pu)
  — both public pages returned HTTP 200. Captured 17 linked notice pages and 54
  direct files, 71 records total after URL deduplication. The 17 linked pages
  were also fetched to collect any attached documents. The archived pages do
  not supply reliable publication dates or source categories for these entries;
  those fields remain empty. Files are retained as absolute public attachment
  links. The old archive's entries and direct file links are not keyword filtered.
- The AOC list and detail APIs are under `https://tauler.seu-e.cat/api/edictes`;
  list pagination uses the official page/total metadata. Document links are
  retrieved from the corresponding official `/api/documents/{uuid}/info` endpoint.
  Stable IDs include the AOC notice ID or a SHA-256 prefix of the legacy source
  URL. The live union produced 271 notices, `clicks: 27` (8 AOC list pages, 2
  municipal archive indexes and 17 linked archive notices), and `truncated: false`.

The municipal site also links to [e-BOP](https://www.diputaciodetarragona.cat/ebop/)
for provincial bulletin insertions. Its linked query is a year-level BOPT search,
not a dedicated municipal board or Cabra-only issue archive, so the general
provincial gazette is outside this municipal capture. The municipal archive and
e-TAULER pages above are the captured sources.

## Planning feed

The municipality's [transparency planning page](https://seu-e.cat/ca/web/cabradelcamp/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic)
links to the [Catalan Urban Planning Register (RPUC)](https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=43036).
The official public API filtered by INE 43036 returns 26 records. The adapter
captures the complete result and each public detail response as normal project
output, separate from announcements. The filtered set includes local plans and
territorial instruments covering Cabra; it is not narrowed by subject or title.
22 records expose approval and publication dates, normalized to `YYYY-MM-DD`;
the other four have no such dates in the detail response. Public detail metadata
lists document IDs/names, but some files reject anonymous downloads. No verified
project geometry is returned, so coordinates remain null and
`publication_ready` is false. The municipality also links the [MUC map viewer](https://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=43036&set-locale=ca).

No public granted-licence register was verified. `licencias.enabled`,
`schedule.enabled` and `geocode.jitter_missing` are false.

## Local validation and evidence

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cabra_del_camp` — 5 tests passed, including a non-urbanism notice, multi-page pagination, stable deduplication and a mid-list failure marked truncated.
- Live `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/` — status `ok`, 271 rows, 27 pages/lists visited, `truncated: false`. All new captures carry `clase: pendiente`.
- The evidence directory contains `anuncios.jsonl`, `anuncios_state.json`, and the separately captured `proyectos.jsonl`.

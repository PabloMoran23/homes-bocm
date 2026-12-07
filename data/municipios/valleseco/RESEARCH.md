# Valleseco — INE 35032

## Official notice sources

- Ayuntamiento, Gestiona board: https://valleseco.sedelectronica.es/board/ — HTTP 200 on 2026-12-07. The public board returned four records, with no “Mostrar más”/pagination request available in the live listing.
- Sociedad Municipal para el Desarrollo de Valleseco, Gestiona board: https://somdevalle.sedelectronica.es/board/ — HTTP 200 on 2026-12-07. This is a separate official municipal entity and dedicated board; one record was returned, with no additional pages.
- Both boards are read with the shared Gestiona reader and deduplicated by its stable source/document IDs. The main and subsidiary notice boards are unioned. No keyword, date, category, or subject filtering is applied.
- The general BOP de Las Palmas and separate procurement services are not included: neither is a dedicated municipal board or municipal issue archive. They can be useful external publication channels, but their independent feeds are outside this capture.

## Live capture

`municipio.anuncios_runner.update` was run with the local manifest and `_output_dir` set to `evidence/`. It returned `status=ok`, 5 notices, `clicks=0`, `truncated=false`; state records `complete=true`. Evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The capture contains four Ayuntamiento records (one subsidy and three historic planning/normative postings) and one Sociedad Municipal record (a public employment notice). All five retain their original title, board URL, document URL, procedure and category where supplied. Documented publication dates are `2026-12-07`, three entries dated `2010-10-15`, and `2025-08-01`; no dates were inferred. The source supplies expediente values on the subsidy and employment items. Descriptions are retained as supplied. New rows remain pending classification.

The board count is the complete result exposed by each currently accessible board, not a claim that the notices represent a historical archive. The municipal landing page shows a “Más publicaciones” control and the official ordinance book describes the electronic edict board; the board reader uses the dedicated board endpoints. No access denial or failed page occurred in this live run. The local capture is evidence, not a complete historical export.

## Planning and other coverage

- Official Gobierno de Canarias Archivo de Planeamiento, Valleseco: https://www3.gobiernodecanarias.org/aplicaciones/archivoplaneamientopt/pages/consulta/islaMunicipio.jsp?municipio=32&provincia=35 — HTTP 200; its instrument index identifies four general-planning entries and no development plans, catalogs, municipal ordinances, or execution instruments in the displayed counts.
- The archive and municipal planning material identify the Normas Subsidiarias as the current baseline. A normal project record is emitted for this verified municipal plan, with publication date `1995-05-29` as shown by official planning material. Geometry is unavailable from the checked record, so coordinates remain null and `publication_ready` is false.
- Municipal planning page: https://valleseco.es/valleseco/obras-publicas-planeamiento-y-urbanismo/ . Useful dedicated PGO viewer: https://www.pgo.valleseco.es/map/ . These do not replace the notice capture.
- Licences remain disabled because no public granted-licence register was verified. Schedule is disabled and missing-coordinate jitter is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_valleseco`: 3 tests passed. Tests cover a non-urbanism employment notice, a multi-page/truncated result preserving both pages, union of the two official boards, and stable planning identity without fabricated coordinates.
- Live announcement update: `status=ok`, 5 rows, complete, no page clicks or failures.

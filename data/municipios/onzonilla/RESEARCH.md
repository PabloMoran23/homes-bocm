# Onzonilla — INE 24105

## Announcement capture

The official Ayuntamiento website links its “Tablón de Anuncios” to the
Gestiona electronic seat. The capture uses the shared Gestiona reader and the
seat's dedicated public board:

- https://ayuntamientodeonzonilla.sedelectronica.es/board/ — HTTP 200 on the
  live read, 12 notices, 1 “Mostrar más” request, 2 listing pages, complete.
- https://www.aytoonzonilla.es/ayuntamiento/tablon-de-anuncios/ — municipal
  website's tablon page; it directs to the electronic seat. No separate
  additional municipal archive/list was exposed there.
- https://ayuntamientodeonzonilla.sedelectronica.es/info.0 — official seat
  home, identifies the Tablón de anuncios service.

All 12 board rows were captured without subject, category, or date filtering.
Categories present: Anuncios (7), Presupuesto (2), Empleo Público (1), and
Ordenanzas y reglamentos (2). All records expose a publication date, category,
procedure, expediente, description and official document-preview URL. No row
exposed an end date. Publication dates range from 2023-09-07 to 2026-11-27.
Examples include an initial 2027 budget approval (2026-11-27), a 2026 public
employment notice (2026-01-27), school-material subsidies (2026-09-09), and
antifraud-plan documents (2023-09-07). Full output is in `evidence/anuncios.jsonl`
and its completeness state in `evidence/anuncios_state.json`.

The municipality also links a dedicated regional planning archive and current
public-planning search from its Normativa Urbanística page:

- https://www.aytoonzonilla.es/ayuntamiento/urbanismo/ — municipal page linking
  the two official Castilla y León services.
- https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlai.do?bInfoPublica=S&municipio=105&provincia=24
  — current public-planning search, HTTP 200 during research.
- https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&municipio=105&provincia=24
  — archive of approved planning instruments, HTTP 200 during research. It
  includes a municipal NUM publication dated 2026-06-17 and linked regional
  planning map at https://idecyl.jcyl.es/siur/index.html?id=24105.

These are official planning references, but they are regional planning-document
catalogues rather than a municipal feed of concrete project/execution records;
the municipal page itself describes the archive as approved instruments. No
project geometry or municipal project register was verified, so
`proyectos.enabled` remains false. The general BOP de León and independent
procurement profile are useful complementary sources, not part of this
municipal board capture.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_onzonilla`
passed 3 tests, including non-urbanism notice preservation and multi-page
pagination. The required live call to `municipio.anuncios_runner.update` with
`manifest._output_dir` set to the provided `evidence/` directory returned
`status=ok`, 12 rows, 1 click, `truncated=false`.

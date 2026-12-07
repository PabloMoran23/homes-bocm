# Obejo: notice capture and planning research

Research and live capture performed 2026-12-06. All requests were public read-only GETs.

## Notice sources

- [Municipal Tablón de anuncios](https://obejo.es/ayuntamiento/tablon_de_anuncios/): followed the archive's own “Entradas más antiguas” links through all 77 pages. The archive exposed 382 entries; all 382 individual post pages were fetched for published dates, category metadata, descriptions, expediente references, and attachments. No subject, category, or date filtering was applied.
- [Anuncios municipales](https://obejo.es/ayuntamiento/anuncios-municipales/): 91 official file links captured.
- [Ayudas y Subvenciones](https://obejo.es/ayuntamiento/ayudas-y-subvenciones/): 13 file links reviewed; 2 added unique documents after URL deduplication against Anuncios municipales.
- [Documentos, Bandos section](https://obejo.es/ayuntamiento/documentos/): 9 public edict links reviewed. All 9 overlapped the municipal notice file index and were deduplicated.

The capture visited 462 pages: 77 archive pages, 382 article detail pages, and 3 document indexes. It produced 475 unique notice records. The complete state was `complete: true`, with no failed pages, loops, or caps. Explicit publication dates were available for 384 records and ranged from 2014-01-24 to 2026-04-16. The captured records preserve 78 expediente references, 399 descriptions, 121 attachment groups, and the WordPress category slugs where present; document-list entries retain their published list label. No source procedure value was exposed. Dates absent from the source remain empty. All new records are `clase: pendiente`.

The [Ayuntamiento's e-office board](https://obejo.sedelectronica.es/board/) was checked and returned “Sede Electrónica Indeterminada” rather than a board. The municipal website archives above are accessible official alternatives and supplied notices, so the live capture is not empty or blocked. The [general BOP Córdoba](https://bop.dipucordoba.es/) is a separate provincial gazette; it is not included as a municipal feed. No dedicated BOP municipal board/archive was found. The municipal [Empleo page](https://obejo.es/empleo/) links to external employment services and does not expose a separate municipal notice list.

## Planning source and output

The official [Documentos page](https://obejo.es/ayuntamiento/documentos/) has a dedicated “Documentos urbanísticos” section with 11 linked planning documents. The official transparency [Información jurídica archive](https://transparencia.obejo.es/seccion-portada/iii-informacion-de-relevancia-juridica/) also lists the four Pozo de las Pilas PGOU innovation documents. Its separate [Planificación y evaluación section](https://transparencia.obejo.es/seccion-portada/ii-informacion-sobre-planificacion-y-evaluacion/) says there are no indicators. The older municipal PGOU category link described on the [urbanism transparency page](https://obejo.es/transparencia-en-materias-de-urbanismo-obras-publicas-y-medio-ambiente/) redirects to the homepage; the newer Documents page exposes the actual planning files.

The adapter groups the 11 files into two project records: the PGOU innovation for Pozo de las Pilas (4 files) and the modification for regularizing built non-urban land around Estación de Obejo (7 files). Their direct public PDF links are in `evidence/proyectos.jsonl`. The source gives no explicit publication or approval dates and supplies no project geometry, so those fields remain empty and `publication_ready` is false. No granted-licence register was verified; licences and schedule are disabled, and missing-coordinate jitter is disabled.

## Verification evidence

- Live `municipio.anuncios_runner.update` capture: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` (475 rows, complete).
- Live planning inventory capture: `evidence/proyectos.jsonl` (2 records).
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_obejo`: 3 tests passed, including a non-urbanism notice and second-page pagination.

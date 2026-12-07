# Santa Elena de Jamuz: capture research

## Official notice sources

- [Gestiona notice board](https://aytosantaelenadejamuz.sedelectronica.es/board/) is linked from the municipal site as its electronic notice board. The adapter delegates to the shared Gestiona reader, which follows its Wicket “Mostrar más” sequence and preserves the document preview URL, expediente, procedure, category, description, publication date, and source ID.
- [Municipal website notice archive](https://www.aytosantaelenadejamuz.com/tablon-de-anuncios/) is a separate official archive. Its Essential Grid exposes ten public notice cards per `/page/N/` route. The capture walked pages 1–48; page 48 contains eight notices and page 49 returns HTTP 404, the archive end. It captures all card entries, without category, subject, or date filtering. Canonical post links are used as stable IDs; the archive's publication epoch is converted to an ISO date and its filter terms are retained in `categoria`.
- The [municipal urban-planning information page](https://www.aytosantaelenadejamuz.es/ayuntamiento/normativa-municipal/urbanismo/) links to Castilla y León's [public planning archive](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlai.do?bInfoPublica=S&municipio=154&provincia=24) and information-in-public route. The official archive page identifies municipality 24154. Its initial page loads the document rows through JavaScript; the read-only AJAX results request returned only the table headers and no document rows in this capture. No reliable current project feed was therefore available to ingest, so `proyectos.enabled` remains false. The municipal [normativas and ordenanzas page](https://www.aytosantaelenadejamuz.com/normativas-y-ordenanzas/) is a collection of laws and orders, not a planning-project feed.
- The [Boletín Oficial de la Provincia de León](https://bop.dipuleon.es/) is a general provincial gazette, not a dedicated Santa Elena de Jamuz board or issue archive; it is outside this municipal capture. The municipal website also links to its [profile of the contractor](https://aytosantaelenadejamuz.sedelectronica.es/contractor-profile), a separate procurement service, outside this capture.

## Live capture

Executed `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`. It completed successfully and wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` as capture evidence.

- Result: 480 notices, `truncated: false`, 48 pagination steps reported by the runner, `complete: true`.
- Source union: 2 current Gestiona board notices and 478 municipal website archive cards. IDs are deduplicated across sources.
- Publication dates: present on all 480 records (explicit Gestiona dates and archive `data-date` timestamps); ISO format `YYYY-MM-DD`.
- Descriptions: present on 479 records. Original category values are present on all 480 (Gestiona catalogue category or archive filter terms). Both Gestiona records include procedure and expediente. No end dates, file names, or attachment links were exposed in the captured listing rows; source notice/post links are included. Each record retains its source as `origen`.
- Archive traversal: 48 successful public archive pages, 10 cards each on pages 1–47 and 8 on page 48; page 49 returned 404, confirming the end of the sequence.
- No gaps were reported by the successful live capture. This covers the exposed current electronic board and the public municipal website archive; it does not include unrelated provincial gazette issues or the separate procurement feed.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_santa_elena_de_jamuz` passes. Tests cover a non-urbanism municipal notice, source date/category extraction, and pagination with a deduplicated union.

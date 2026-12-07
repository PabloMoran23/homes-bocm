# La Guardia (45071): official notices and planning coverage

## Notice sources reviewed

- [Official Gestiona notice board](https://ayuntamientolaguardia.sedelectronica.es/board/): read with `municipio.gestiona_board.read_board` through the municipal adapter. At the live capture on 2026-12-06, the board showed **Todos**, five rows, and no “Mostrar más” control or archive link. All five were returned; `clicks=0`, `truncated=false`.
- [Municipal website](https://laguardiatoledo.es/): its “Información Municipal” home list and linked categories expose public posts, while the public [WordPress posts API](https://laguardiatoledo.es/wp-json/wp/v2/posts?per_page=100&page=1&_embed=1) exposes the complete archive. The adapter reads every page without date, category, or subject filters. The API reported 1,038 posts on 11 pages (100 per page except the last); all pages returned successfully. The adapter unions these with the Gestiona records. Capture: **1,043 records total**, `clicks=10`, `truncated=false`.
- [Municipal employment and development page](https://laguardiatoledo.es/empleo-y-desarrollo/) is an example of a public category page and links to notices and their documents. The complete REST archive was used instead of limiting capture to that category.

The five Gestiona rows have three distinct publication dates spanning 2025-01-16 through 2026-11-23 (2025-01-16, 2026-11-18, and 2026-11-23; the last occurs three times). All five include the original category, procedure, expediente, and description. The 1,038 website posts have publication dates from 2014-05-20 through 2026-11-20 and preserve their original category/categories; 997 have an excerpt, 649 include at least one linked attachment, and procedure/expediente fields are not exposed in the archive API. Dates come from the explicit publication-date field. No missing dates were filled in.

The official page [Urbanismo](https://laguardiatoledo.es/urbanismo/) is a static summary of two Diputación investment projects from 2023 (street paving and the municipal pool bar), not an active planning inventory. The municipal news archive includes occasional planning-related posts but is not a dedicated, current planning register. Therefore `proyectos.enabled=false`; no normal project feed is verified. `licencias.enabled=false`, `schedule.enabled=false`, and `geocode.jitter_missing=false`.

The dedicated [sede contractor profile](https://ayuntamientolaguardia.sedelectronica.es/contractor-profile-list) and the general [Boletín Oficial de la Provincia de Toledo](https://bop.diputoledo.es/) are separate procurement/provincial services, not municipal boards or dedicated municipal issue archives, so they are not part of this capture.

## Capture evidence and validation

The live run used `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/`. It wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`; source snapshots are `evidence/gestiona-board.html` and `evidence/municipal-posts-page-01.json` through `evidence/municipal-posts-page-11.json`. State is complete with 1,043 records.

Parser tests run with the requested interpreter:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_guardia
Ran 3 tests ... OK
```

Tests cover non-urbanism notices, preservation of category/procedure/date and attachments, and two-page archive pagination combined with the Gestiona result.

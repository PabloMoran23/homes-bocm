# Aller municipal sources

## Notice board

Primary source: [Tablón de Anuncios y Edictos del Ayuntamiento de Aller](https://ayuntamientodealler.sede.e-ayuntamiento.es/informacionpublica/infopublica.action?edictos=1), on the official OpenSiac sede `ayuntamientodealler.sede.e-ayuntamiento.es`. The official [Ayuntamiento website](https://www.aller.es/) links to this board. Its public list exposes separate tables by publisher/category. The adapter captures every table headed `EDICTOS DEL AYUNTAMIENTO DE ALLER`, including municipal plenary/board calls and minutes, employment, ordinances/regulations/bandos, and other notices. It leaves out lists for autonomous/state administrations, courts, notaries, and other bodies. No subject or date filters are applied.

Each notice links to an official detail page with publication and end dates and downloadable files. The adapter preserves the list title, municipal category, source document ID, stable ID, official detail/list URLs, documented dates, and all download links. The detail pages were visited for all 90 listed notices. The source labels attachment links generically as “Descargar”; no separate procedure or usable description field was exposed in the detail markup. Dates are absent when not provided. The site’s “Todos” search action returned the same set of rows as the initial board; no separate public archive or pagination control was exposed in the verified response. Therefore the capture covers the complete set returned by that public board response, with 0 pagination clicks and no reader-detected truncation. This does not claim coverage of unpublished or separately archived records.

The official site also has pages for [employment selection](https://www.aller.es/seleccion-de-personal-y-provision-de-puestos), [plenary session minutes](https://www.aller.es/actas-de-las-sesiones-plenarias), and [municipal ordinances and regulations](https://www.aller.es/ast/ordenanzas-y-reglamentos-municipales); their official notice links direct readers to the electronic board. The linked [Perfil de Contratante](https://contrataciondelestado.es/wps/portal/plataforma) is a separate procurement service and is not included in this municipal board capture. The general [BOPA](https://sede.asturias.es/bopa) is also a separate regional gazette, not a dedicated Aller mirror, and is out of scope.

## Planning and other feeds

The official site and board did not expose a reliable, queryable inventory/feed of municipal planning instruments or planning cases. `proyectos.enabled` is therefore false. The board may carry notices about planning when published, but it is not treated as a planning feed. Licences and schedule remain disabled.

## Live capture evidence

Live local capture run through `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/` on 2026-12-07 UTC. The public board returned **90 notices**: 60 municipal plenary/board notices, 4 employment notices, 10 ordinances/regulations/bandos, and 16 other municipal notices. All 90 had an explicit publication date; 17 also had an explicit end date. Publication dates ranged from 2023-07-17 through 2026-12-03. Detail pages exposed 184 downloadable file links across all 90 records. Reader state reports `complete: true`, `clicks: 0`, `rows: 90`; records are marked pending classification by the shared pipeline. The board and detail pages were accessible anonymously.

Parser tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_aller` — 3 tests passed, including a non-urbanism notice and a two-page pagination fixture.

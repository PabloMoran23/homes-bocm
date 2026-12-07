# Urretxu: notice board and planning source research

## Official notice sources

- Spanish municipal notice board and archive: https://www.urretxu.eus/es/component/content/category/ayuntamiento/normativa/tablon-de-anuncios/?Itemid=0
- Archive page 2: https://www.urretxu.eus/es/component/content/category/ayuntamiento/normativa/tablon-de-anuncios/?Itemid=0&start=10
- Basque current-notice mirror within the municipal Normativa page: https://www.urretxu.eus/eu/udala/araudia/#iragarki-taula
- Spanish Normativa page, which also links to the current PGOU documents: https://www.urretxu.eus/es/ayuntamiento/normativa-a/
- Gipuzkoa-hosted Urretxu electronic office: https://udal.egoitza.gipuzkoa.eus/WAS/AYTO/USCServicioCiudadanoVer15WEB/home.do?ayto=077&hizkuntza=ES
- Municipal contractor profile (separate procurement service): https://www.urretxu.eus/es/ayuntamiento/transparencia-a/plataforma-perfil-del-contratante/

The Spanish Tablón de Anuncios category is the municipality's dedicated public archive. Its Joomla paginator exposed two pages: 10 notices on page 1 and 7 on page 2; page 2 exposed no further page. All 17 list entries were read, along with their 17 public detail pages. The separate Basque Normativa section exposes six current notices. All six had a unique publication-date match in the Spanish archive; their translated article URLs and the mirror page URL are retained on those records. The reader unions and deduplicates the two board views.

The live capture visited 21 public pages: 2 Spanish listing pages, 17 notice details, the Basque mirror page, and the planning page used for the normal project output. `anuncios_runner.update` returned `status=ok`, 17 rows, `truncated=false`, and state `complete=true`. The 17 notices have stable IDs derived from their canonical municipal article URLs. Each has a publication date and author. The detail pages yielded descriptions on 16 records and 23 attachment links across 15 records. The published board category is recorded as `Tablón de Anuncios`; individual procedures, end dates, and a more specific original category are not separately exposed by the board. No such values were inferred. All 17 detail requests succeeded.

Captured publication dates span 2018-05-11 through 2026-05-05. Records cover every subject present in the list, including planning, licences and notices unrelated to urbanism (for example “Convocatoria elección Juez de Paz”, published 2023-09-20, and “Aprobación inicial de la constitución y estatutos de la Asociación de Municipios del Camino Ignaciano”, published 2024-12-10). Captured notices remain `pendiente` for subsequent classification.

The public archive is complete through its exposed paginator. It currently exposes 17 entries; removed or otherwise unexposed historical notices cannot be recovered from that archive. The general Boletín Oficial de Gipuzkoa and the separate contractor profile are not municipal-board feeds and are outside this capture. Board articles link to individual Gazette publications where applicable; those links are retained as attachments. The municipality's Normativa page has a “Boletines oficiales” heading but no separate municipal issue archive link.

The Gipuzkoa-hosted electronic office was also checked for a second public notice list. Its anonymous home page exposes municipal services and procedures but no notice-board or public-edict archive links. No additional public municipal board was exposed there.

## Planning output

The Normativa page verifies the “Texto refundido aprobado definitivamente” PGOU and exposes its municipal document links. The project output contains this one verified municipal plan as `publication_ready=false`, without geometry or coordinates. The page records definitive approval on 2021-09-14 and links to the BOG publication dated 2021-10-26. This planning record is separate from the announcement capture. No reliable public register of granted licences was verified; licences remain disabled.

## Evidence and validation

- Live announcement output: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
- Planning output: `evidence/proyectos.jsonl`.
- Raw HTML source snapshots and URL, status, size, and SHA-256 index: `evidence/source_pages/`.
- Parser tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_urretxu` (3 tests passed), including non-urbanism coverage and pagination.

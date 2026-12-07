# Cella: notice and planning source research

Capture reviewed: **2026-12-06**. All source access was public and read-only.

## Notice sources

1. **Electronic notice board (Gestiona):** [https://cella.sedelectronica.es/board/](https://cella.sedelectronica.es/board/). The official [electronic office home](https://cella.sedelectronica.es/info.0) links to “Tablón de anuncios.” The shared `municipio.gestiona_board.read_board` reader followed the initial listing and five “Mostrar más” requests: six listing pages visited in total. The listing exposed the long-term public archive, with dated documents back to 2013.
2. **Municipal website Bandos archive:** [https://www.cella.es/category/bandos/](https://www.cella.es/category/bandos/). This is an official municipal archive, separate from ordinary news categories. Its WordPress public API is [https://www.cella.es/wp-json/wp/v2/posts?categories=60&per_page=100&page=1](https://www.cella.es/wp-json/wp/v2/posts?categories=60&per_page=100&page=1). The API reported 47 posts on one page. The adapter returns the union of this archive and the Gestiona board and removes repeated source URLs.

## Live capture

Ran `municipio.anuncios_runner.update` with `manifest._output_dir` set to the job `evidence/` directory. Result: **161 notices**, `truncated=false`, `complete=true`; the saved files are `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. The runner's `clicks=5` counts the additional Gestiona requests; the first board page and single Bandos API page are not clicks.

| Source | Rows | Listing pages read | Dated | Date range | Metadata captured |
| --- | ---: | ---: | ---: | --- | --- |
| Gestiona board | 114 | 6 (first page + 5 requests) | 114 | 2013-03-15 to 2026-12-02 | 114 titles, URLs, dates, expediente, procedure, original category and description; no explicit end dates or separate attachment URLs in the listing |
| Website Bandos | 47 | 1 API page | 47 | 2016-08-15 to 2026-06-25 | 47 titles, URLs and category; 45 descriptions and 21 posts with attachment links; no expediente, procedure or end dates exposed by this archive |
| **Union** | **161** | **7 source pages** | **161** | **2013-03-15 to 2026-12-02** | **161 globally unique stable IDs** |

The Gestiona source categories were preserved as published: Urbanismo (37), Ordenanzas y reglamentos (33), Órganos de gobierno (28), Presupuesto (7), Anuncios (4), Bandos (3) and Empleo Público (2). The municipal website rows retain the original `Bandos` category. Captures are left as pending classification by the shared pipeline.

## Other source boundaries and planning

The electronic office links to the [Boletín Oficial de la Provincia de Teruel](https://236ws.dpteruel.es/DPT/bopt.nsf/inicio.xsp) and a separate contractor profile. These are general provincial-gazette and procurement services, not dedicated Cella board archives; they are outside this municipal capture. Documents that the municipality mirrors on its own board are included there.

The board contains urbanism notices and historic planning documents, but research did not verify a reliable, current municipal inventory of planning projects with a trackable status. The provincial BOP and regional planning references are publications or records from other authorities, not a municipal project feed. Accordingly `proyectos.enabled=false`; this is planning-project coverage, not a gap in notice capture. No separate public licence register was verified. `licencias.enabled=false`, `schedule.enabled=false`, and `geocode.jitter_missing=false`.

## Validation and partial coverage

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cella` passed (3 tests). Tests include a non-urbanism notice, a two-page archive, and a union with partial-source signaling. The live capture found no inaccessible pages, page loops, or caps. Gestiona's exposed `preview-document` URLs are preserved as source URLs; separate attachment links are not exposed in its listing rows.

# Guillena municipal source research

Research and live capture: 2026-12-07. Public, read-only HTTP access only.

## Municipal notices

The capture is the deduplicated union of two dedicated municipal sources:

1. [Electronic-sede notice board](https://guillena.sedelectronica.es/board/), the official Gestiona board. The shared `municipio.gestiona_board.read_board` reader fetched its initial page and followed two Wicket “Mostrar más” requests (three board pages total). It returned 23 notices. Captured original board fields include document title, official preview URL, expediente, procedure, category, description, and publication date where supplied.
2. The official site's [Tablón de Anuncios](https://guillena.org/inicio/atencionciudadana/tablon-de-anuncios/) and its public WordPress category API (`https://guillena.org/wp-json/wp/v2/posts?categories=12&per_page=100&page=N`). The category is `Tablon` (ID 12); the published archive reported 286 posts across three API pages. Records retain the official post URL, published date, category, text description, and exposed attachment links.

Live `municipio.anuncios_runner.update` result: **309 notices**, 286 municipal-site archive records and 23 active sede-board records; five pagination actions reported by the runner (three archive pages plus two additional board-page fetches); `truncated: false`, `complete: true`. Publication dates explicitly available in the combined capture range from **2020-08-31** to **2026-12-04**. Category was supplied on all 309 records, description on 307, expediente and procedure on 23, and attachment links on 277. The sources did not expose a publication end date in these records. All records remain pending classification. The full local capture is in the job's `evidence/anuncios.jsonl` and state in `evidence/anuncios_state.json`.

The source-specific list and archive are both included regardless of notice subject. The public category archive is the site's exposed published archive; no older pagination or additional municipal notice category was linked from its notice-board page/API response. The board and archive were reachable during capture. No known page failures or caps occurred.

## Planning and other feeds

The municipality maintains a dedicated [PGOM information page](https://guillena.org/inicio/pgom/) and official [DOCUMENTACION PGOM archive](https://guillena.org/category/documentacion-pgom/). The archive is exposed through WordPress category ID 106 and yielded 10 posts on one page, each with at least one linked document. `backfill_proyectos`/`update_proyectos` emitted 17 planning-document records from those posts, preserving source URLs and publication dates when available. They have no verified parcel geometry, so the adapter marks them not publication-ready and geometry unavailable.

Useful official references outside the municipal notice capture include the [Portal de Transparencia planning indicator](https://transparencia.guillena.es/es/transparencia/indicadores-de-transparencia/indicador/50.-Plan-General-de-Ordenacion-Urbana-PGOU-00002/) and the [BOJA PGOM initial-approval announcement](https://www.juntadeandalucia.es/boja/2026/60/62). The general [Boletín Oficial de la Provincia de Sevilla](https://www.dipusevilla.es/) and independent procurement service are not municipal dedicated notice boards, so they are not unioned into this capture.

There is no verified public municipal register of granted licences or construction schedules in the sources reviewed. Accordingly, `licencias.enabled` and `schedule.enabled` are false, and `geocode.jitter_missing` is false.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_guillena` passes (2 tests). Coverage includes a non-urbanism notice with its attachment and a two-page archive traversal.

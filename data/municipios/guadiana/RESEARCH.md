# Guadiana — INE 06903

## Official notice coverage

The municipal homepage identifies itself as the official website and links to
the electronic sede. The sede identifies the public **Tablón de anuncios**.
The verified notice feed is the public Gestiona board:

- https://guadiana.sedelectronica.es/board/ — HTTP 200 on 2026-12-06. Read by
  `municipio.gestiona_board.read_board` through the live
  `municipio.anuncios_runner.update` capture. It returned 2 notice rows on one
  page, no “Mostrar más” pager, 0 continuation clicks, and
  `truncated: false` / `complete: true`.
- https://guadiana.sedelectronica.es/info.0 — linked as the sede home by the
  official municipal website and indexed as the sede landing page. Direct
  retrieval in the local read-only check followed a redirect loop; the dedicated
  `/board/` route remained available and was captured successfully.
- https://www.ayuntamientoguadiana.es/ — official municipal homepage. It links
  the sede, the Plan General page, and the municipal site's dated news archive.
  The archive contains general news as well as occasional notices, but is not
  presented as a mirror/archive of the electronic notice board. It is not
  treated as a second notice feed. A Blogger label archive is available at
  https://www.ayuntamientoguadiana.es/search/label/Anuncios; it lists a subset
  of posts under that label rather than a complete cross-category board mirror.

The two captured rows preserve their official preview-document URLs and all
metadata shown by the board. Both provide title, expediente, procedure,
category, description, and publication date. Captured metadata:

| Title | Publication date | Expediente | Procedure | Original category |
| --- | --- | --- | --- | --- |
| BOP 214 9-11-2026 EXPOSICION TARIFAS 2027 | 2026-11-09 | 141/2021 | Procedimiento Genérico | Ordenanzas y reglamentos |
| Listado Definitivo de Candidatos 2025-2026 | 2025-01-17 | 266/2018 | Procedimiento Genérico | Anuncios |

The second row is a non-urbanism notice and is retained with the other row;
there are no subject, category, or date filters. The board rows expose a
`preview-document` link for each notice. The board did not expose separate
attachment URLs in its listing. The live JSONL and board HTML snapshot are in
`evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, and
`evidence/board_page_1.html`.

No dedicated municipal notice archive or municipal mirror hosted by the
Diputación was found linked from the official municipal or sede pages. The
general Boletín Oficial de la Provincia de Badajoz is a useful related source,
but it is outside this municipal-board capture; likewise the separate national
procurement profile is not included. The official homepage links the BOP at
https://www.dip-badajoz.es/bop. A separate public procurement profile is linked
from the sede under “Perfil de contratante”; neither is a dedicated municipal
board archive.

## Planning and licences

https://www.ayuntamientoguadiana.es/p/blog-page_19.html is the municipality's
dedicated Plan General Municipal page. It labels the instrument “En fase de
aprobación inicial” and links its planning and environmental documents hosted
by Box. The adapter exposes this as one planning record, preserving all 53
official document links. No approval/publication date or geometry is stated on
the page and none is inferred. `publication_ready` is false and all coordinate
fields remain null. This supports `proyectos.enabled: true` for the published
planning instrument, but not a full inventory of individual development
projects. No reliable public register of granted licences was verified;
`licencias.enabled` is false. Scheduled ingestion and missing-coordinate jitter
are disabled.

## Validation and evidence

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_guadiana -v` — 3 tests passed: official plan
  document parsing with missing dates, a non-urbanism notice, and two-page
  pagination through the shared Gestiona reader.
- Live `anuncios_runner.update` with `manifest._output_dir` set to the supplied
  `evidence/` directory — `status: ok`, 2 rows, 0 continuation clicks,
  `truncated: false`.
- Live Plan General extraction — `status: ok`, 1 planning record, 53 document
  links, no fabricated dates or coordinates.

All network access was public and read-only. No external site, database,
deployment, or GitHub was written.

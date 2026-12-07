# Voto — INE 39102

Verified live on 2026-12-06. The capture covers the municipality's dedicated
notice archive and the public notice board in its official electronic seat.
It does not filter by subject. The shared capture pipeline leaves all new
notices pending classification.

## Official announcement sources

- [Municipal Tablón de anuncios archive](https://ayuntamiento-voto.com/category/tablon-de-anuncios/)
  — HTTP 200. It exposes eight posts, dated from 2020-11-14 through 2024-07-24.
  The archive contains notices across subjects, including family mediation,
  employment/service information, an ordinance, a bridge public-information
  notice and subsidy information. It has no further archive-page link.
- [Official Gestiona notice board](https://ayuntamiento-voto.sedelectronica.es/board/)
  — HTTP 200; it explicitly says no elements were found. The shared Gestiona
  reader confirmed the empty state. This is recorded as a source result, not a
  failed read.
- [Official WordPress API archive query](https://ayuntamiento-voto.com/wp-json/wp/v2/posts?categories=10&per_page=100&page=1&_embed=1)
  — HTTP 200, `X-WP-Total: 8`, `X-WP-TotalPages: 1`; this is the complete
  machine-readable Tablón archive. Its post category values are retained as
  published (`Tablón de anuncios`, often together with `Noticias de Voto`).
  Publication dates are the dated posts shown by the archive. Two attachments
  were exposed among the eight posts; their links are retained.

No additional page was advertised by the Tablón archive or API. The municipal
`Noticias` stream is separate from the dedicated Tablón and is not merged into
the announcement capture. The municipal `Licitaciones` section is also separate.

## Planning output

The municipal homepage links to a dedicated [Normativa category archive](https://ayuntamiento-voto.com/category/normativa/).
Its [official API query](https://ayuntamiento-voto.com/wp-json/wp/v2/posts?categories=13&per_page=100&page=1&_embed=1)
reports four records on one page. They are the municipality's dated planning
document posts:

- 2023-02-07 — `MODIFICACION PUNTUAL DE LAS NORMAS SUBSIDIARIAS EN VOTO 1/2021`
- 2020-10-01 — `CATÁLOGO DE EDIFICACIONES EN SUELO RÚSTICO`
- 2020-10-01 — `INFORME SOSTENIBILIDAD AMBIENTAL`
- 2020-10-01 — `MODIFICACIÓN PUNTUAL DE LAS NORMAS SUBSIDIARIAS DE VOTO`

These are written through the normal project output separately from notices.
They have official document links but no verified project geometry, so their
records have null coordinates/geometry and `publication_ready: false`. The
general [AUCAN planning archive](https://www.territoriodecantabria.es/urbanismo/aucan)
is useful for plan reference but was not treated as an active project feed.
No public granted-licence register was verified. Licences and schedules remain
disabled; missing-coordinate jitter is disabled.

## Implementation and live result

The adapter reads all pages reported by WordPress's `X-WP-TotalPages`, retains
each post under an ID derived from its WordPress post ID, deduplicates the union
with the Gestiona document IDs, and marks the result truncated on failed pages,
missing page counts or safety limits. It does not infer a procedure or dates
from post prose. Dates are ISO archive publication dates; the content body and
attachment links are retained as available.

Live `municipio.anuncios_runner.update` with the manifest output directory set
to `evidence/` returned `status: ok`, 8 notices, `truncated: false`, and
`complete: true`. It visited the one API archive page and the one Gestiona
board page; there were no additional API pages or Gestiona “Mostrar más” clicks.
All eight notices have a published date. The date range is 2020-11-14 to
2024-07-24. Separate live project extraction returned four planning records.

Evidence saved under the job's `evidence/` directory includes the municipal
archive HTML, the raw Tablón and Normativa API responses, response metadata,
the Gestiona board HTML, and local `anuncios.jsonl`, `anuncios_state.json`, and
`proyectos.jsonl` captures.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_voto`
passes 4 deterministic tests, including a non-urbanism notice, two-page archive
pagination, repeated-page truncation detection and separate planning-document parsing. No external writes,
deployment, database access or GitHub operations were performed.

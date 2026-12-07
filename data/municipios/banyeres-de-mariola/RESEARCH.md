# Banyeres de Mariola — INE 03021

## Official notices

The municipal electronic office is the Sedipualb@ tenant at
https://banyeresdemariola.sedipualba.es/. Its [electronic notice board](https://banyeresdemariola.sedipualba.es/tablondeanuncios/)
is the dedicated official municipal list. The board exposes current notices, an
[RSS feed](https://banyeresdemariola.sedipualba.es/tablondeanuncios/tablon_rss.aspx),
and the public archive at
https://banyeresdemariola.sedipualba.es/tablondeanuncios/default.aspx?pub=false.
That archive has a year selector and a 28-page selector. It can be read anonymously;
the adapter uses the site's ASP.NET postback and cookie to visit all pages.
Each notice detail page exposes its official notice code, description (when
provided), and downloadable documents.

The capture combines the current list, RSS, all archive pages, and each unique
notice detail page. IDs use the stable municipal announcement code. Dates come
from the published board row or RSS; end dates are left empty when the board has
no end date. Detail pages do not expose per-notice category or procedure fields;
the list's area selector is only a search filter, so no category was inferred.
The separate provincial BOP and the Plataforma de Contratación del Sector Público
linked from the e-office are not municipal board mirrors and were not captured.

## Planning output

The municipal [Planeamiento Municipal](https://www.portademariola.com/planeamiento-municipal/?lang=es)
page links the current Normas Subsidiarias text, normative plan, definitive approval
edict, urban classifications, constraints and UE sheets. The Generalitat's
[DOGV 9938 (2024-09-17)](https://dogv.gva.es/datos/2024/09/17/pdf/2024_9155_es.pdf)
states the current planning basis is the Normas Subsidiarias approved on
1997-07-28 and published in BOP issue 254 on 1997-11-05. The adapter emits this
verified planning instrument in the normal project output with the linked source
documents and those explicitly documented dates. No current municipal list of
individual urban interventions with verified project geometries was found;
coordinates remain empty and `publication_ready` is false. No granted-licence
register was found.

## Live capture and validation

Captured locally on 2026-12-07 to `evidence/` using
`municipio.anuncios_runner.update` with the manifest output directory set to that
path. Results: 844 unique notices, 27 archive page advances across all 28 pages,
and `truncated: false` / `complete: true`. The current list and RSS were also
read and deduplicated into the archive union. The adapter visited 874 source pages
in total: current list (1), RSS (1), archive (28), and detail pages (844). All
detail requests succeeded. Published dates span 2022-02-03 to 2026-12-03; 844
notices have a documented publication date and 843 have a documented end date.
The source exposes a notice code for all 844, non-empty descriptions for 16, and
1,491 attachment links across the notice detail pages. Categories and procedures
are not exposed per notice. New captures retain `clase: pendiente`.

The live planning adapter emitted one NNSS record with nine municipal/GVA plan
documents plus the DOGV approval source. No source dates or coordinates were
invented.

Deterministic validation with
`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_banyeres_de_mariola`:
3 tests passed, including a non-urbanism notice, a two-page archive postback,
absolute attachment links, dates, and the planning document parser.

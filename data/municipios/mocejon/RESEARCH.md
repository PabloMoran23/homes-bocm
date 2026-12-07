# Mocejón: sources and capture

Research and live capture completed 2026-12-07. The manifest uses the official
Gestiona reader for the municipal notice board. Captured notice rows and state
are preserved in the supplied evidence directory as `anuncios.jsonl` and
`anuncios_state.json`.

## Notice sources reviewed

- Official municipal sede landing page: https://mocejon.sedelectronica.es/info.0
- Official full notice board: https://mocejon.sedelectronica.es/board/
- The landing page links to the board. The board exposes one all-category list
  with a “Mostrar más” Wicket control; it has no separate public archive control
  or additional board list. The shared reader followed the initial page and all
  seven pagination requests. The captured records link to their official
  `preview-document` pages, which are the source document links exposed by the
  list.
- The official sede also exposes the transparency catalog
  https://mocejon.sedelectronica.es/transparency and contractor profile
  https://mocejon.sedelectronica.es/contractor-profile-list. These are separate
  services, not municipal notice-board mirrors; the contractor profile is an
  independent procurement service. The transparency catalog shows an
  “Urbanismo, obras públicas y medio ambiente” section, but the public page
  reviewed did not expose a current planning-project inventory or planning
  feed. It is not treated as another notice board.
- The municipal website's Urbanismo page is
  https://www.mocejon.es/ayuntamiento/urbanismo. It did not expose a public
  current planning inventory. The town news page
  https://mocejon.es/areas/urbanismo is news, not a formal notice archive.
- The MIVAU official Castilla-La Mancha planeamiento summary lists Mocejón
  (INE 45102) with Normas Subsidiarias, 1993:
  https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/Castilla-La%20Mancha.pdf
  This is a reference entry, not a municipal feed of current projects or
  published planning notices. No reliable municipal planning feed was verified,
  so `proyectos.enabled` is false. Licences and schedule capture are also
  disabled as required.
- The Boletín Oficial de la Provincia de Toledo is a general provincial
  gazette: https://bop.diputoledo.es. It was not included as a municipal source.
  No dedicated Mocejón gazette or municipal issue archive was found there.
  Useful separate link: Perfil de contratante above; neither it nor the general
  BOP is a gap in municipal notice-board coverage.

## Live capture

Ran `municipio.anuncios_runner.update` with `manifest._output_dir` set to the
provided `evidence/` directory. Result: 78 notices, seven “Mostrar más” clicks,
`truncated: false`, `complete: true`. This covers eight board responses: the
initial page and seven Wicket pagination responses. All 78 rows are retained;
there was no subject, category, or date filtering. IDs use the shared reader's
stable Gestiona source/document identity.

The source list supplied publication dates, expediente, original category,
procedure, description, document ID, and preview URL for all 78 rows. All 78
publication dates were explicit, from 2014-03-14 through 2026-11-20. The board
did not supply an end date for any row. Original categories were:

| Source category | Notices |
| --- | ---: |
| Anuncios | 36 |
| Ordenanzas y reglamentos | 28 |
| Órganos de gobierno | 5 |
| Ayudas y Subvenciones | 5 |
| Empleo Público | 2 |
| Bandos | 2 |

Procedures and other source metadata are kept unmodified in each evidence row.
The capture includes employment, ordinances, government, grants, general
announcements, and bandos. No live access or pagination gap was observed.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_mocejon`
passes two deterministic tests, including a non-urbanism employment notice
and a two-page paginated board response.

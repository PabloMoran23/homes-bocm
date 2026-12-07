# Olost — INE 08149

## Official announcement sources

- [Municipal notice board](https://www.olost.cat/tauler_anuncis) — HTTP 200 on
  2026-12-06. It links to the AOC e-TAULER and exposes two direct municipal
  archive documents: the initial approval notice and text of the Centre Cívic
  regulation. These links carry no explicit publication dates.
- [AOC e-TAULER for Olost](https://tauler.seu-e.cat/inici?idEns=814960009) — the
  municipal page's dedicated official notice-board mirror. The SPA's public API
  [lists notices](https://tauler.seu-e.cat/api/edictes?ens=814960009&locale=ca&page=0)
  in 71 pages (`page=0` through `page=70`), with `totalEdictes: 709`; the
  reader requests every page and does not apply subject, category, or date
  filters. The public [RSS listing](https://tauler.seu-e.cat/api/rss?ens=814960009&locale=ca&page=1)
  exposes only seven current items, so it was used as a cross-check, not as the
  archive source.
- Useful separate official indexes: [Olost transparency, action and
  regulations](https://seu-e.cat/ca/web/olost/govern-obert-i-transparencia/accio-de-govern-i-normativa)
  links the Generalitat's [RPUC planning search](https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=08149).
  The RPUC Angular shell and public query endpoint were checked. A request to
  its basic-search API with `municipi=08149` returned 16 rows containing other
  municipalities (including Solsona and Barcelona), so no Olost project feed
  could be verified reliably and `proyectos.enabled` is false. No coordinates
  or project records are inferred. The Diputació de Barcelona's [CIDO local
  planning index](https://cido.diba.cat/normativa_local/6904533/planejament-urbanistic-ajuntament-dolost)
  is a useful dedicated planning catalogue, but is not a second notice board.
  General provincial gazettes and the independent procurement profile are not
  part of this municipal-board capture.

## Live capture and coverage

Ran the shared `municipio.anuncios_runner.update` on 2026-12-06 with
`manifest._output_dir = evidence/`. Result: `status=ok`, 711 deduplicated rows,
70 additional pages, `truncated=false` and `anuncios_state.complete=true`.
The capture contains all 709 AOC archive entries plus the two direct files on
the municipality's own board page. The archive page count and total were
reported by the public API; no page failed or repeated.

For AOC entries, the listing supplies title, description, original category
and document type classifications, source status, and explicit publication
and withdrawal dates. All 709 list entries had a publication date, 708 had a
withdrawal date, and publication dates ranged from 2018-10-30 to 2026-12-03.
There were 50 distinct original classification paths. The two municipal PDF
links have no source date, so their dates remain empty. IDs include the AOC
entity and notice number (`aoc-etauler-814960009-<id>`); municipal file IDs are
stable hashes of their official URLs. Each record links to its official notice
detail page, and AOC records also retain the official signed-evidence endpoint
as an attachment link. The paginated listing does not expose expediente or
file-name fields; these remain blank rather than being inferred from titles.
No attachments were downloaded.

The capture writes `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json`. The shared pipeline assigns all new rows
`clase: pendiente` for later classification. The board capture is complete for
the exposed AOC archive and municipal page; it does not claim coverage of
unrelated provincial publications or a separate procurement service.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_olost`
  — 2 tests passed. Tests cover a non-urbanism employment notice, stable
  metadata/date parsing, a second archive page, the municipal mirror, and a
  failed-page truncation signal.
- The live runner capture returned 711 rows with `truncated=false`.

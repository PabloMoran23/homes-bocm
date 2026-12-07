# Mont-ras — INE 17110

## Official notice sources

- The [municipal e-Tauler page](https://mont-ras.cat/seu-electronica/tauler-danuncis-electronic/)
  links to the AOC board at
  [tauler.seu.cat/inici.do?idens=1711000000](https://tauler.seu.cat/inici.do?idens=1711000000).
  The public read redirects to `https://tauler.seu-e.cat/inici?idEns=1711000000`.
  Its public JSON API provides `GET /api/edictes` pages, per-notice details and
  signed evidence files. The list includes both `ACTIU` and `HISTORIC` notices.
- The municipality's [Edictes page](https://mont-ras.cat/seu-electronica/acces-directe-a-la-seu-electronica/edictes/)
  embeds a dedicated Mont-ras list of BOP Girona edicts with direct PDF links
  from `ssl4.ddgi.cat`. This is a municipal mirror, so it is included. The page
  currently exposes 25 items and has no pagination or older archive links. Its
  list includes one Diputació de Girona notice about the BOP fee agreement with
  Mont-ras; it is retained because it appears in this dedicated municipal list.
- Seu-e.cat's separate [Tauler d'edictes i anuncis archive](https://seu-e.cat/ca/web/mont-ras/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis)
  exposes six older rows dated 2019–2021 with official document links. This
  static list is older than the AOC e-Tauler records and supplements its archive.

## Capture and metadata

Live capture ran on 2026-12-06 using
`municipio.anuncios_runner.update` with `manifest._output_dir` set to
`evidence/`. It fetched all three AOC pages (`page=0..2`, `size=100`; 284
reported notices), the single Seu-e archive page (6 rows), and the single
municipal BOP mirror page (25 rows). Three high-confidence title matches across
the sources were merged while retaining their mirror links. The result is 312
unique notices. All categories and status tags were retained; no keyword,
subject, date, or active/history filter was applied. AOC detail/evidence
endpoints were read for every listed notice.

The saved `evidence/anuncios_state.json` reports `complete: true`, 312 rows,
and two AOC pagination steps. Source metadata counts:

- AOC e-Tauler: 284 notices, publication dates 2021-11-17 through 2026-11-20;
  end dates on 279 notices; original subject and document-type classifications
  on 280; expediente and source filename in signed evidence on 284; stable
  official detail/evidence and document links on all 284.
- Seu-e archive: 6 notices, publication dates 2019-01-03 through 2021-03-16;
  direct attachment links on all 6. The page did not expose withdrawal dates or
  expediente values for these rows.
- Municipal BOP mirror: 25 items before deduplication (22 additional records);
  BOP year/issue and edict numbers are preserved, with official PDF links. Its
  summary does not state publication dates, categories, or procedures, so these
  fields remain empty.

Evidence files are `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`,
and `evidence/proyectos.jsonl`. The municipal mirror exposes only its current
25-item listing without pagination; no broader BOP archive is linked from that
page. No general provincial gazette stream or separate procurement service was
used as a notice source.

## Planning, licences and schedule

The [municipal POUM workspace](https://mont-ras.cat/pla-dordenacio-urbana-municipal-poum-mont-ras/)
is an official, dedicated planning feed. It documents the current POUM drafting
process and exposes five linked planning PDFs. The adapter writes one POUM
record with those document links. It has no verified geometry or explicit
publication/approval date in the extracted feed, so dates and coordinates are
left empty and `publication_ready` is false. `proyectos.enabled` remains true.

No complete public register of granted licences was verified; `licencias.enabled`
is false. No municipal schedule feed was verified; `schedule.enabled` is false.
Missing-coordinate jitter is disabled.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_mont_ras` — 5 tests passed.
- Live `anuncios_runner.update`: `status=ok`, 312 rows, `truncated=false`.
- Live POUM extraction: one project, five official PDF links, no fabricated
  dates or geometry.

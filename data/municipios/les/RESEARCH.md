# Les — research and capture evidence

## Official sources

- [Municipal Tablero Anuncios](https://les.es/index.php/tablero-anuncios/): the
  official municipal website exposes a static list of attached documents. The
  live response contained 26 file blocks. The page has no publication dates,
  categories, descriptions, or procedures for those files; no dates were inferred
  from filenames or upload directories.
- [e-TAULER, Ajuntament de Les](https://tauler.seu.cat/inici.do?idens=2512140003):
  linked by the municipality's [transparency notice-board page](https://seu-e.cat/ca/web/les/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis).
  Its public API is `https://tauler.seu-e.cat/api/edictes?ens=2512140003&locale=ca`.
  The API exposes the dedicated municipal board's historic records and provides
  detail pages and document-resolution links. The general BOP and separate
  procurement service were not treated as notice-board sources.
- The transparency page also offers legacy [announcements](http://www.les.es/anuncios.html)
  and [edicts](http://www.les.es/edictos.html) through 2016. Both URLs returned
  HTTP 404 during the live capture. This archival gap is retained in the output
  state as `complete: false` / `truncated: true`.
- The municipal [Urbanisme page](https://les.es/index.php/urbanisme/) contains no
  planning inventory. The notice boards do carry individual urbanism notices,
  which are captured with all other subjects. Since no reliable project feed was
  verified, `proyectos.enabled` is false. No public granted-licence register was
  verified either.

## Live capture

Validated on 2026-12-06 using the read-only public endpoints above and
`municipio.anuncios_runner.update`, with `manifest._output_dir` set to this
directory's sibling `evidence/`.

- Municipal WordPress notice page: 1 page visited, 26 file notices.
- e-TAULER list: all 4 pages visited (page size 100; page counts 100, 100, 100,
  and 58), 358 records total. Every record had a detail request; each listed
  source classifications, a publication date, a withdrawal date and a document
  attachment reference. All 358 were tagged `HISTORIC` at capture time.
- e-TAULER detail pages: 358 visited; 716 stable document-info links preserved
  (edict and diligence document UUIDs). The available dates span
  2018-11-22–2026-09-17 for publication and 2018-12-15–2026-11-20 for withdrawal.
  All 358 descriptions were present; all original classification arrays were
  retained. A `Matèries` category was present on 32 records (27
  `Contractació pública`, 3 `Urbanisme`, 2 `Ordenances i reglaments`). The
  source supplied no expediente or `Procediments` value in these records.
- Union written to `evidence/anuncios.jsonl`: 384 notices (358 e-TAULER and 26
  municipal-page records). The municipal-page records have no documented dates.
  Every output record remains `clase: pendiente` for shared downstream review.
- The runner visited 365 URLs in total (1 municipal page, 4 e-TAULER list pages,
  358 e-TAULER detail pages and 2 legacy archive checks); its `clicks` field is
  364 because the runner reports visits minus the initial page. The two 404
  archive URLs are the only verified coverage gap; they make the capture
  truncated while preserving all successfully captured records.

Raw capture output and state are in `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json`. The e-TAULER document URLs use the official
public document-resolution API, which returns the current file URL when opened.

## Planning and other feeds

The site links to an Urbanisme page but it is empty; it is not a project feed.
The board contains published planning notices and those are included in the
announcement union, independently of the disabled normal project output.
`licencias.enabled`, `schedule.enabled`, and coordinate jitter are disabled.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m
unittest municipio.test_les` passes 3 deterministic tests. Coverage includes a
non-urbanism employment notice, a two-page source list, ISO date conversion, and
preservation of the source's original classification.

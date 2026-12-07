# L'Ametlla del Vallès — INE 08005

Verified live on 2026-12-07. The notice capture is complete for the accessible
current municipal board and the linked historical municipal e-TAULER archive.
It captures all subjects and categories without date or keyword filters.

## Official sources and coverage

- [Current municipal notice board](https://ametlladelvalles.eadministracio.cat/board/)
  — HTTP 200, Gestiona portal. The shared `municipio.gestiona_board.read_board`
  reader loaded the initial page and followed two Wicket “Mostrar més” requests:
  21 active notices total. Each row exposes title, expediente, procedure,
  category, description, publication date, and an absolute preview-document URL.
- [Municipal transparency entry for the board](https://seu-e.cat/ca/web/ametlladelvalles/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis)
  — links directly to the municipal notice board and describes it as the place
  for notices, announcements, and procedures in progress.
- [Linked “Antic tauler d'anuncis”](https://tauler.seu.cat/inici.do?idens=800570005)
  — redirects to the AOC e-TAULER application. The page itself is a JavaScript
  shell; its public read-only API is
  `https://tauler.seu-e.cat/api/edictes?ens=800570005&locale=ca&page=N`.
  The API reports 493 historical municipal notices on zero-based pages 0–49;
  all 50 pages were read, including the final three-record page. It exposes
  stable notice IDs, title, description, publication and removal dates, source
  tags, and original classifications (subject, document type, and provenance).
  No subject or category was filtered. The official detail page is retained as
  each archive record's URL; it is where AOC exposes record-specific documents.
- [Municipal territory and urbanism page](https://www.ametlla.cat/municipi-per-temes/territori-i-urbanisme)
  and [official planning information page](https://www.ametlla.cat/ajuntament/informacio-oficial/urbanisme)
  — useful planning documents and links, but not a structured, current register
  of planning cases. The new POUM is still being prepared. Therefore
  `proyectos.enabled: false`; planning notices on the boards remain in the
  announcement capture.

The live capture used `municipio.anuncios_runner.update` with
`manifest._output_dir` set to `evidence/`. It wrote 514 unique notices:
21 current Gestiona notices and 493 AOC archive notices, with no cross-source
duplicate IDs. The runner reports 51 pagination steps (2 current-board clicks
and 49 archive page transitions), `truncated: false`, and
`anuncios_state.complete: true`. All 514 records have an explicit publication
date (range 2016-02-02 through 2026-12-04); 435 have an explicit end/removal
date (range 2018-12-31 through 2024-09-24). The output preserves each source's
published categories and procedures when supplied. Archive rows retain all
original AOC classification dimensions, while the current board rows retain
the Gestiona procedure and category fields. Every captured record remains
`clase: pendiente` for later classification.

No general BOPB feed or standalone procurement profile is included: those are
separate provincial/procurement services, not the municipality's dedicated
notice board or its archive. The municipal board provides its official
[contractor profile link](https://contractaciopublica.gencat.cat/ecofin_pscp/AppJava/perfil/ametlla)
for reference.

## Validation and evidence

- Parser tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_l_ametlla_del_valles`
  — 1 test passed. It verifies both pages are read, a non-urbanism employment
  notice is retained, original category and documented dates are preserved, and
  the result is complete.
- Live evidence: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
- Licences and scheduled ingestion are disabled; missing-coordinate jitter is
  false. No coordinates or dates were synthesized.

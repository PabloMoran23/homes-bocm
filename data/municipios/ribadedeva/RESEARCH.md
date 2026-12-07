# Ribadedeva — INE 33055

Research and live read performed 2026-12-06. Public, read-only capture. New notice rows remain `pendiente` for later classification; original source categories and procedure fields are preserved where exposed.

## Official notice sources

- Current municipal notice board: <https://ribadedeva.sedelectronica.es/board/>. The official Ayuntamiento home links its “Sede electrónica” and labels the current Gestiona-hosted board “Tablón de anuncios”. The shared Gestiona reader follows its Wicket “Mostrar más” request.
- Municipal historical archive: <https://ribadedeva-ant.sede.e-ayuntamiento.es/informacionpublica/infopublica.action>. The official home links this legacy sede as “Consulta publicaciones...” and explicitly says it covers announcements/records submitted before 2019-11-28. Its municipal board response exposes six category tables: Formación y Empleo, Otros Anuncios y Edictos, Ayudas y Subvenciones, Convenios de colaboración, Mancomunidad Llanes Ribadedeva, Plenos and active employment pools (31 rows were present across these tables on the capture date). Each row's detail page was opened and its exposed description and file download links were retained. The separate “Tablón de Anuncios y Edictos de otras Administraciones” was identified but excluded because it is not the municipal board.
- Useful unrelated official links surfaced on the Ayuntamiento home: <https://www.ribadedeva.es/> links the general BOPA, the independent state procurement profile, BDNS, and planning transparency information. Those are not dedicated municipal notice-board mirrors; they are outside this capture. The BOPA is a general Principado gazette and is not reported as a missing municipal feed.

## Notice capture and coverage

`municipio.anuncios_runner.update` was run with `manifest._output_dir = evidence/`. Result: `status=ok`, 41 rows, `clicks=1`, `truncated=false`, state `complete=true`.

- Current Gestiona board: 10 notices across the initial page and one AJAX “Mostrar más” page. Source page visits: 2 (board plus AJAX page). Original categories include Anuncios, Empleo Público and Ayudas y Subvenciones. The reader retained title, official preview URL, publication date, expediente, procedure and description when present.
- Legacy municipal archive: 31 notices in the one public archive listing, with 31 detail pages visited. Its rows span all exposed municipal categories; capture is not filtered by topic. The detail pages exposed publication dates for all 31 rows and 56 attachment links in total. Legacy source IDs use the official record ID, and attachment URLs retain the official download query while dropping only ephemeral session IDs.
- Total visited for notices: 33 HTTP pages (2 current-board pages, 1 legacy listing and 31 legacy detail pages). All 41 captured records had an explicitly published date and description field. No missing date was filled. The resulting capture is at `evidence/anuncios.jsonl`; state is `evidence/anuncios_state.json`.

The legacy board is the official pre-2019-11-28 archive linked from the Ayuntamiento home; its surfaced list currently consists of 2019 entries. No additional public municipal archive link was exposed on the official home or the current board. The current board and the archive were both read successfully with anonymous access. No access denial or failed page was encountered.

## Planning feed and normal project output

The Ayuntamiento home links the Principado de Asturias public Registro de Planeamiento y Gestión Urbanística: <https://www54.asturias.es/rpgur/action/publico/welcome>. Its public search form explicitly includes Ribadedeva (concejo ID 55). The public query returned 117 records over eight result pages. The adapter retains the 105 records in “Vigente” or “Tramitación” state as the separate `proyectos` output; the 12 “Histórico” records are not presented as current projects. These are register records with expediente, classification, official detail URL and status. The public listing has no verified publication dates or project geometry, so dates are absent and no coordinates are inferred (`publication_ready=false`).

Live project extraction wrote 105 unique records to `evidence/proyectos.jsonl`; pages visited were the search form, one submitted query, and seven subsequent result pages (9 total). This is a Principado planning register, not the general BOPA and not a procurement feed. `licencias.enabled=false` because no separate granted-licence register was verified. Scheduling and missing-coordinate jitter are disabled.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_ribadedeva` passed 2 tests. Coverage includes an employment notice (non-urbanism) from the legacy board and deterministic multi-page Gestiona parsing with a notice on each page. The live announcement runner and project extraction both completed successfully.

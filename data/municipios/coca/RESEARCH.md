# Coca (Segovia) municipal capture research

## Official sources checked

- Municipal Gestiona notice board: <https://coca.sedelectronica.es/board/>.
- Official seat map of site: <https://coca.sedelectronica.es/sitemap.0>. It exposes the general board and category boards for Anuncios, Ayudas y Subvenciones, Bandos, Empleo Público, Ordenanzas y reglamentos, Órganos de gobierno, Presupuesto, and Urbanismo. The adapter discovers these links from the map at capture time and reads each with the shared Gestiona reader, including its “Mostrar más” pagination.
- Municipal transparency portal: <https://coca.sedelectronica.es/transparency>. It links to the board and identifies the Urbanismo, Obras Públicas y Medio Ambiente section; the board category pages are the public current/archive notice lists used for capture.
- The site map also links a “Histórico del Perfil del Contratante” hosted by Diputación de Segovia: <https://sedeelectronica.dipsegovia.es/portal/tablonVirtual.do?opc_id=176&pes_cod=-1&ent_id=38>. This is the separate procurement profile archive, so it is outside this municipal notice-board capture. The general Boletín Oficial de la Provincia is likewise a separate feed and was not treated as a municipal board.
- The municipality’s public site is <https://www.coca.es/>. It returned HTTP 403 from the live capture environment and did not yield a verifiable planning inventory. The seat’s notice board does include urban-planning notices, which are captured as notices without treating that notice list as a complete project inventory.

## Live capture

Ran `municipio.anuncios_runner.update` with the loaded manifest’s `_output_dir` set to the requested `evidence/` directory. Capture completed successfully on 2026-12-06:

- Feeds/pages: 9 official board lists (general plus all 8 category pages discovered from the sitemap), plus the site map itself.
- Pagination: 2 shared-reader “Mostrar más” clicks across the board lists.
- Result: 14 unique notice records after deduplication; `truncated: false` / `complete: true`.
- The category lists returned 14, 1, 10, 0, 0, 1, 2, 0, and 0 records respectively before cross-list deduplication. The general list and Anuncios list each needed one pagination click.
- Original categories present in the unique result: Anuncios (10), Presupuesto (2), Bandos (1), and Órganos de gobierno (1). Original procedures were retained, including Elecciones, Certificados o Informes, Planeamiento de Desarrollo, Elaboración y Aprobación del Presupuesto, Padrón Fiscal, Cierre y Liquidación del Presupuesto, and Corporación y Cargos Públicos.
- Publication dates were explicitly shown for all 14 records and normalized to ISO dates, spanning 2024-11-08 through 2026-12-01. The source supplied no end date for these records. The planning notice dated 2026-11-30 is included; other categories with no current notices remain represented by successful empty category-board reads.
- Captured notice rows remain `clase: pendiente` as required by the shared pipeline. Source document preview links are retained on each row.

Raw HTML snapshots of the site map and first page of each board list, plus `anuncios.jsonl` and `anuncios_state.json`, are preserved under the requested `evidence/` directory. The shared reader also fetched the extra Wicket pages reported by its click count; their records are preserved in `anuncios.jsonl`.

## Planning, licensing, and schedule coverage

No reliable, complete municipal planning inventory/feed was verifiable. The official seat exposes only notices grouped under Urbanismo; those notices are included in `anuncios.jsonl`, but do not establish a complete planning-project register. Accordingly, `proyectos.enabled` is false. No public licensing register was verified (`licencias.enabled: false`); schedule capture is disabled (`schedule.enabled: false`). Missing geocodes are not jittered.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_coca` passed (3 tests). Tests cover source-map parsing, cross-list deduplication, and a non-urbanism notice on a paginated board.

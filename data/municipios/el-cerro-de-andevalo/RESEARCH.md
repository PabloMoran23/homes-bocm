# El Cerro de Andévalo: notice and source research

Capture checked on 2026-12-06 using public, read-only HTTPS requests. The adapter's `anuncios` reader returns the union of the current Gestiona board and all files exposed in the municipality's official publications lists. The board and municipal archive both returned data; the run completed without a reader cap or failed page.

## Official notice sources

- Current municipal sede board: <https://elcerrodeandevalo.sedelectronica.es/board/>. This is a Gestiona board and is read through the shared `municipio.gestiona_board.read_board` reader. It returned 8 current notices.
- Municipal “Tablón de Edictos y Anuncios” archive: <https://www.elcerrodeandevalo.es/es/ayuntamiento/publicaciones-oficiales/Tablon-de-Anucios-y-Edictos/>. The crawl followed all exposed archive pages (pages 1–9) and included both the `Edictos` and `tablon` file collections.
- Other separate lists linked by the municipal sitemap under “Publicaciones oficiales”: <https://www.elcerrodeandevalo.es/es/ayuntamiento/publicaciones-oficiales/Bandos/>, <https://www.elcerrodeandevalo.es/es/ayuntamiento/publicaciones-oficiales/Convocatorias/>, <https://www.elcerrodeandevalo.es/es/ayuntamiento/publicaciones-oficiales/actas/>, <https://www.elcerrodeandevalo.es/es/ayuntamiento/publicaciones-oficiales/juntas/>, <https://www.elcerrodeandevalo.es/es/ayuntamiento/publicaciones-oficiales/Ordenanzas/>, and <https://www.elcerrodeandevalo.es/es/ayuntamiento/publicaciones-oficiales/Comisiones/>. Each was read in full: pages 1–9 for Tablón/Edictos, pages 1–6 for Convocatorias, and one page each for the other five lists. Files were deduplicated by their canonical official document URL.
- The municipal site is served on the Diputación de Huelva web domain infrastructure and those lists are dedicated municipal publications, so they are included. The general BOP de Huelva and standalone procurement service are not municipal notice boards and are outside this capture.

## Live capture

`municipio.anuncios_runner.update` ran with `manifest._output_dir` set to the supplied `evidence/` directory. Result: 558 records, `truncated: false`, `complete: true`; 8 current sede notices plus 550 unique files from the municipal publications lists. By official list, the files break down as Tablón/Edictos (242), Bandos (118), Actas (70), Convocatorias (54), Comisiones (41), Ordenanzas (22), and Juntas (3). The original archive section/path is retained as `categoria`.

The 8 current board notices document publication dates from 2026-10-23 through 2026-11-25. All 8 include a title, explicit publication date, expediente, original category, procedure, description, and official notice URL. No explicit end dates were present. Archive list pages expose titles, source section, and official document URLs but no publication dates or expediente metadata in the listing; those dates were left blank rather than inferred from filenames or PDFs. All 558 records remain `clase: pendiente` for downstream classification.

Source evidence was saved in `evidence/source_pages/` (20 municipal listing-page HTML files, the live board HTML, and `index.json` mapping listing pages to URLs); normalized capture output and state are in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

## Planning, licensing, schedule

The municipality publishes a PGOU and plans at <https://www.elcerrodeandevalo.es/es/areas-tematicas/Urbanismo/pgou/planos/> and in its transparency page at <https://www.elcerrodeandevalo.es/es/gobierno-abierto/portal-transparencia/resultados-de-transparencia/Esta-publicado-el-Plan-General-de-Ordenacion-Urbana-PGOU-y-los-mapas-y-planos-que-lo-detallan.-00027/>. These are static planning documents, not a reliable feed of ongoing municipal planning proposals or projects, so `proyectos.enabled` is false. Urbanism notices published in the board and archives remain included above without filtering. No reliable public register of granted licences was verified (`licencias.enabled: false`). No municipal schedule feed was verified (`schedule.enabled: false`). Missing geocodes are not jittered.

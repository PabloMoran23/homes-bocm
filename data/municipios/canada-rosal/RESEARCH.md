# Cañada Rosal (41901): research and capture

## Official sources

- **Electronic notice board:** [Tablón Electrónico de Edictos](https://sede.canadarosal.es/tablon-1.0/do/entradaPublica?ine=41901). This is the municipality-specific public board (`ine=41901`). Its unfiltered listing is paginated at `d-16544-p`; page 2 is followed from the official page link. Rows expose reference, category/subject, summary, origin, publication timestamp, expiry date, document PDF, and a permanent document URL. No category or date filters are submitted.
- **Municipal notice archive:** [Bandos y Comunicados](https://www.canadarosal.es/es/ayuntamiento/bandos-y-comunicados/), including [page 2](https://www.canadarosal.es/es/ayuntamiento/bandos-y-comunicados/index.html?page=2). This separate municipal list has its own older public notices and attachments, so its records are added to the board capture. The site intermittently omits pagination markup despite returning a full ten-card page; the adapter advances to the observed `page=2` URL in that case, and marks repeated or failed pages truncated.
- The municipal [official website](https://www.canadarosal.es/) links notices to the board's permanent documents. Its [transparency portal](https://transparencia.canadarosal.es/es/) has transparency indicators and documents, but no additional general notice-board list was verified.
- The [BOP Sevilla](https://bopsevilla.dipusevilla.es/publica/consulta-de-bops/) is a general provincial gazette, not a Cañada Rosal-specific issue archive. The separate Diputación [electronic contracting service](https://sedeelectronicadipusevilla.es/) is procurement-specific. Both are useful references but outside this municipal-board capture scope.

## Live capture

Captured through `municipio.anuncios_runner.update` with `manifest._output_dir = evidence/` on 2026-12-05 at 20:46 CET. Output is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

- **31 unique notices:** 20 from the electronic board and 11 from the municipal Bandos y Comunicados archive; no duplicate IDs.
- **Pages:** electronic board pages 1 and 2 (10 rows each); archive pages 1 and 2 (10 and 1 rows). The archive detail pages for all 11 entries were also fetched to retain their descriptions and image/document links.
- **Electronic board metadata:** publication date on 20/20 (2025-10-21 through 2026-12-04); expiry date on 20/20 (2026-12-10 through 2027-10-01); category, reference/expediente, origin/procedure, summary, PDF and permanent URL on all 20.
- **Board categories:** Convocatoria (6), RECURSOS HUMANOS (4), Bandos (3), ORDENANZAS Y REGLAMENTOS (3), Empleo (2), PRESUPUESTOS (1), Contratación (1). This includes non-urbanism notices such as employment, budget, public meetings, and labor elections.
- **Bandos archive metadata:** displayed exposure period on 11/11 (2020-03-12 through 2025-12-01 start dates; 2020-04-12 through 2026-01-06 end dates); descriptions were present as text on 3/11 detail pages and attachment links on 11/11. The source labels these as a displayed date range, so they are retained as exposure dates, not treated as publication dates.
- Runner state: `rows=31`, `clicks=2`, `complete=true`; parser tests pass. No page failure or loop occurred in the saved capture.

## Coverage limits and planning

The electronic board exposes its current notice list, while the separate municipal archive found during research is specifically **Bandos y Comunicados**. The accessible archive therefore adds older bandos and communications but does not provide a full historical archive for every board category. No other all-category archive was exposed. Current public feeds were read completely; historic coverage for expired employment, budget, procurement, planning, and other non-bando notices is not verified.

The official site has a [PBOM page](https://canadarosal.es/es/serviciosmunicipales/noticias/PLAN-BASICO-DE-ORDENACION-MUNICIPAL-PBOM/) dated 2023-10-31 with a consultation document, and a [Plan Municipal de Vivienda y Suelo](https://www.canadarosal.es/es/ayuntamiento/plan-municipal-de-vivienda-y-suelo/) approved in 2018. These are static documents, not a reliable, updated planning-project register. No current project feed was verified, so `proyectos.enabled=false`. No public licence register was verified (`licencias.enabled=false`); schedule capture remains disabled.

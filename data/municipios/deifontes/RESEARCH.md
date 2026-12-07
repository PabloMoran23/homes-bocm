# Deifontes: sources and capture

## Official notice board

- The Ayuntamiento's official website links its “TABLÓN DE ANUNCIOS” directly to the municipal Gestiona notice board: https://ayuntamientodeifontes.sedelectronica.es/board/ . The same page links a separate contractor profile and transparency portal.
- The official municipal website is https://www.ayuntamientodeifontes.es/ . Its “SEDE ELECTRÓNICA y PORTAL DE TRANSPARENCIA” link points to https://ayuntamientodeifontes.sedelectronica.es/info.2 . The public news archive at https://www.ayuntamientodeifontes.es/noticias/ is a general editorial archive, not a second notice board; its Bando/news posts are not treated as an official gazette. The electronic board is the authoritative notice list.
- The public Deifontes-specific notice list in the municipal sede is `/board/`. It exposed seven rows, all with official preview-document links. The shared Gestiona reader found no “Más publicaciones” control and made no AJAX pagination requests. The read completed normally (`truncated: false`). The board exposes no separate historical archive or date-filtered archive. Accordingly, all seven notices present in this live board reading were captured, without subject or category filtering.
- Useful separate links: municipal transparency portal https://ayuntamientodeifontes.sedelectronica.es/transparency/588426b1-21b3-4027-88ee-6951448594db/ ; contractor profile https://ayuntamientodeifontes.sedelectronica.es/contractor-profile-list ; provincial BOP https://bop.dipgra.es/ . The BOP is a general provincial gazette, and the contractor profile is a separate procurement service; neither is included as a municipal board feed. The official general website's tablón link already resolves to the captured board, so no additional dedicated municipal mirror was found.

## Live capture

Ran `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`.

- Board: https://ayuntamientodeifontes.sedelectronica.es/board/
- Pages visited: 1 initial board page; 0 “Más publicaciones”/Wicket pages.
- Notices: 7; state `complete: true`, `clicks: 0`, `truncated: false`.
- Documented publication dates span `2024-07-15` through `2026-12-01`. The board did not provide end dates for these rows.
- Available row metadata captured: stable Gestiona ID, title, preview-document URL, publication date, expediente, original category, procedure, and description. No attachment links beyond the official preview-document URLs were exposed in the board rows.
- The capture contains employment notices, a judge-of-the-peace vacancy, a subsidy announcement, traffic-camera resolution, and other administrative notices. All are left pending downstream classification.
- Preserved live response and capture files under `evidence/`: `board_source.html`, `planning_transparency_source.html`, the failed public-project modal response `planning_transparency_modal.html`, `anuncios.jsonl`, and `anuncios_state.json`.

## Planning and other coverage

The transparency page visibly labels “2.1. PROYECTOS EN TRAMITACIÓN (5)”, “2.2. ORDENANZAS Y REGLAMENTOS (33)”, and “2.3. OTRAS DISPOSICIONES (2)”. Opening the first entry through the public Wicket interface returned a modal whose source response said “No se ha podido cargar el documento”; no project records, dates, or official project documents could be verified from that public inventory. For that reason `proyectos.enabled` is false and no project output is claimed. The transparency category counts alone are not treated as project records. No comprehensive public licence register or execution schedule was verified; `licencias.enabled` and `schedule.enabled` are false, and missing-coordinate jitter is disabled.

The official site also links the general provincial BOP and the national contractor profile. These are useful references but are not dedicated Deifontes municipal board archives, so omissions from those unrelated services do not make this municipal-board capture incomplete.

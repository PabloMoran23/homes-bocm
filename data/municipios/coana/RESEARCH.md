# Coaña: notice board and planning sources

## Official sources checked

- Current municipal sede: <https://coana.sedelectronica.e-ayuntamiento.es/>. Its homepage identifies the municipal electronic notice board and links the former archive, marked as covering publications before 2025-10-07.
- Current board, with “Todas las áreas” selected by default: <https://coana.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx>.
- Current board RSS: <https://coana.sedelectronica.e-ayuntamiento.es/tablondeanuncios/tablon_rss.aspx>. It returned 20 entries, a subset of the 29 rows on the board page, so the complete listing page is the capture source.
- Official former board archive: <https://coana.sede.e-ayuntamiento.es/action/infopublica?method=enter>. This source labels itself as access to information and records before 2025-10-07. It contains five tables and 169 notices on one public page. Its public “Todos” form action was checked and returned the same 169 entries; no continuation page was exposed.
- Municipal planning inventory: <https://ayuntamientodecoana.com/ordenanzas-municipales/>. Under Urbanismo, the municipality lists the Normas Subsidiarias de Planeamiento del Concejo de Coaña and links its definitive revision in BOPA no. 108 of 2011-05-12. The official document is <https://www.asturias.es/bopa/2011/05/12/2011-08908.pdf>.

The general BOPA is a provincial gazette, not a dedicated Coaña issue archive, so it is not ingested as an announcements feed. The separate public procurement profile is also outside the municipal notice-board capture. Both can be reached from official municipal pages.

## Live capture

Executed `municipio.anuncios_runner.update` with `manifest._output_dir` set to this job's `evidence/` directory. The reader visited one current listing page and one legacy archive page, then opened all 198 linked notice details. All requests completed, IDs were unique, and the runner reported `truncated: false` / `complete: true`.

| Source | List pages | Notices | Publication dates | End dates | Attachment links |
| --- | ---: | ---: | --- | ---: | ---: |
| Current board | 1 | 29 | 2025-12-30 to 2026-12-02 | 29 | 29 |
| Former board archive | 1 (five tables) | 169 | 2020-10-22 to 2025-08-11 | 2 | 169 |
| Deduplicated union | 2 | 198 | 2020-10-22 to 2026-12-02 | 31 | 198 |

Dates are taken from the boards' publication/exposure fields. Current notice detail pages also supplied a publication seal timestamp for all 29 current records. The old archive supplied a publication date and attachment for each record; only two old entries exposed a planned end date. Neither source explicitly provided description, procedure, category, or expediente fields in the extracted detail pages, so those fields were left unset. Files captured locally as source evidence are `evidence/coana-current-list-page-1.html` and `evidence/coana-legacy-list-page-1.html`; normalized notices and run state are in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

## Coverage limits

The accessible former-board archive's oldest listed publication date is 2020-10-22; no earlier public archive page or older board link was exposed. The old archive's newest listed date is 2025-08-11 and the new board's oldest is 2025-12-30. These pages did not expose a failed or additional page to retrieve, but the capture cannot establish whether notices outside the available records exist for the intervening period or before the archive's earliest record. The current RSS is capped at 20 entries, so it is not used as a complete source. No authentication or write operation was used.

## Separate planning output

The official municipal urbanism inventory verifies the current Normas Subsidiarias. The adapter writes that one plan to normal `proyectos` output separately from notices, with its documented BOPA publication date and official document URL. The linked regional planning register and map viewer are useful references, but the municipal page describes development documentation as partial and no reliable searchable feed of individual planning actions was verified. The plan record is therefore a limited inventory, not a complete list of current urban works. Licences and schedule remain disabled; missing-coordinate jitter is disabled.

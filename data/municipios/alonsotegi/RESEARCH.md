# Alonsotegi municipal sources

## Official notice boards

The municipal website exposes two public, paginated editions of its general notice board:

- Spanish: [Tablón de anuncios](https://www.alonsotegi.eus/es-ES/Soy-de-alonsotegi/Tablondeanuncios/Paginas/default.aspx)
- Basque: [Iragarki taula](https://www.alonsotegi.eus/eu-ES/Alonsotegikoa-naiz/Iragarkitaula/Orriak/default.aspx)

Both lists expose public archive pages through `?page=N`, five notices per page. The Spanish list reported 175 items over 35 pages; the Basque list reported 174 over 35 pages. The adapter read every page of both editions. It merges the 136 matching bilingual file names, keeping both original PDF links and board page URLs. The live deduplicated capture contains 213 notices: 136 represented in both languages, 39 Spanish-only, and 38 Basque-only. It does not filter by subject.

The notice-list pages provide titles and attached PDFs. They do not expose a notice category, procedure, expediente, descriptive text, or an explicit publication date in the captured list entries. The adapter preserves titles, source/list URLs, and attachment URLs. A date is recorded only in `fecha_en_nombre_archivo` when a valid `YYYYMMDD` prefix appears in the official filename; this field is not interpreted as a publication date. There are 193 such filename dates in the live capture (2018–2026); the other 20 notices have no date metadata in the list/file name. No categories, procedures, descriptions, or expediente identifiers were inferred.

The municipality also provides subject-specific pages (such as employment, ordinances and procurement information). They are not additional general notice boards; the general bilingual board is the all-subject capture source. The [Boletín Oficial de Bizkaia](https://www.bizkaia.eus/es/boletin-oficial-de-bizkaia) is a general provincial gazette, and Euskadi's independent procurement service is a separate feed. Neither is included in this municipal-board capture. The municipality links or refers to gazette notices from its own board as applicable.

## Planning feed

The [municipal PGOU page](https://www.alonsotegi.eus/es-ES/Ayuntamiento/urbanismo/Paginas/pgou.aspx) describes the ongoing review of the General Urban Development Plan and a public consultation seeking resident and organization input. This is a verified municipal planning feed, so `proyectos.enabled` remains true and the adapter emits one current planning-process record with no invented date or geometry. The [planning maps page](https://www.alonsotegi.eus/es-ES/Ayuntamiento/urbanismo/Paginas/planos.aspx) provides adopted plan maps, but does not publish additional dated, discrete projects suitable for the project inventory. No public reliable licence register was verified; licences remain disabled.

## Live capture and evidence

On 2026-12-06, `municipio.anuncios_runner.update` completed with status `ok`, 213 rows, 68 pagination clicks, and `truncated: false` (`complete: true` in `evidence/anuncios_state.json`). All 70 board pages were visited successfully. Source HTML snapshots are preserved under `evidence/source_pages/` (35 Spanish and 35 Basque pages), and parsed rows are in `evidence/anuncios.jsonl`. The normal planning output was also captured to `evidence/proyectos.jsonl` and contains one record.

## Coverage limits

Coverage is complete for the currently exposed pages of the two official municipal notice-board editions. Their exposed archive reports 175/174 records; the capture does not claim older notices that the site does not expose. Attachment links are preserved, but PDFs were not downloaded as part of this listing capture. The pages do not provide explicit categories, procedures, expediente values, descriptions, or publication dates for the listed notices. No access failures or pagination gaps occurred in the live capture.

## Verification

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_alonsotegi` passes. Tests cover a non-urbanism notice and complete pagination across both lists.

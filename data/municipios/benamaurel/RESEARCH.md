# Benamaurel source research

## Public notices

- Primary feed: [Gestiona municipal notice board](https://benamaurel.sedelectronica.es/board/). The public list is labelled “Tablón de anuncios”; the visible selector is “Mostrando: Todos”. The board response has columns for document, expediente, procedimiento, categoría, descripción and publication date. Its current snapshot exposes each document as a separate notice, including related attachments as separate rows.
- Official municipal entry page: [Tablón electrónico](https://www.benamaurel.es/ayuntamiento/tablon-electronico/). It says it displays documents currently in public-exposure phase but exposes no entries or document links in its public HTML. Its official navigation points to the Gestiona board above.
- Public historical archive: [Tablón electrónico archivado](https://www.benamaurel.es/ayuntamiento/tablon-electronico/tablon-electronico-archivado/). The page describes archived / inactive tablón notices, but the inspected public HTML contains no list, notice links or attached documents. The historical archive therefore remains an explicit coverage gap; the current board capture does not claim to include its unexposed historical records.
- These are the official municipal board pages found. The municipal site's general news tags and articles are not dedicated notice-board feeds. No dedicated municipal mirror hosted by Diputación was found.

### Live capture

The requested local capture used `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`. It read the official Gestiona board on 2026-12-06 (UTC capture timestamp in `evidence/anuncios_state.json`). The list showed nine records, no “more results” control, and the shared reader needed zero pagination clicks. The reader returned `truncated: false` and the saved state marks this active-list snapshot complete. The separate historical archive page above is unpopulated, so historic archived notices are not represented by that active-list completeness flag.

Captured rows: 9, with nine stable Gestiona IDs and source document URLs. Publication dates explicitly shown were:

- 2026-12-04: 3 records (local government / plenary minutes).
- 2026-11-27: 3 records (public environmental-licence exposure and two related documents).
- 2026-11-20: 1 record (water and waste tax rolls).
- 2026-11-09: 1 record (electoral figures).
- 2025-06-13: 1 record (jury-candidate list).

The source also provides expediente, procedure and original category metadata for each row; examples include `JG/2026/8`, `PLN/2026/5`, `363/2026`, category “Órganos de gobierno”, category “Anuncios”, and procedures “Convocatoria de JUNTA DE GOBIERNO LOCAL”, “Licencias de Actividad” and “Padrón Fiscal”. The capture retains descriptions and absolute preview-document URLs. No subject filter is applied; the sample includes clearly non-urbanism notices.

Useful but separate sources: the [Boletín Oficial de la Provincia de Granada](https://bop.dipgra.es/) is a general provincial gazette, and the [municipal profile of the contractor](https://www.benamaurel.es/ayuntamiento/perfil-del-contratante/) points to procurement material. Neither is a dedicated municipal notice-board archive, so neither is part of this capture. The municipal notice board already includes municipal tenders/notices when posted there.

## Planning / project source

- Verified current plan feed: [Planeamiento urbanístico municipal](https://www.benamaurel.es/ayuntamiento/planeamiento-urbanistico/). It identifies the current instrument as the Normas Subsidiarias (NNSS), states approval on 28/11/2002, and links 29 administrative, text and plan documents, including Andalucía's official planning document service.
- The adapter emits one current-plan record with `fecha_aprob: 2002-11-28` and all 29 absolute document links. The authority page does not provide project geometry, coordinates or an individual works feed; geometry is left empty and `publication_ready` is false. Individual works are not inferred from unrelated news.
- No reliable public licence register was identified. Licence/public-exposure announcements remain included through the all-category notice board. Accordingly `licencias.enabled` and `schedule.enabled` are false, while `proyectos.enabled` is true for the verified current plan.

## Validation and limitations

- `python -m unittest municipio.test_benamaurel` passes 3 tests, including a non-urbanism notice and a simulated multi-page Gestiona response.
- Live notice capture: 9 rows, 0 pagination clicks, active board complete, no capture error.
- Live planning parser check: 1 current NNSS record and 29 linked documents.
- The archived municipal tablón page is accessible but has no exposed entries, so its historical contents cannot be verified or included. No unsupported dates or coordinates were added.

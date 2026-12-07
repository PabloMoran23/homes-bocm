# Polopos municipal sources

## Public notices

Primary source: [official e-sede notice board](https://polopos.sedelectronica.es/board/). The Ayuntamiento's public website links its “Tablón de Anuncios” to the same e-sede, so this is the dedicated municipal board. It is a Gestiona board and is read through the shared `municipio.gestiona_board.read_board` reader, with `anuncios.enabled: true` and this exact `anuncios.board_url` in the manifest.

The official website also exposes a separate [Participación > Anuncios](https://www.polopos.es/participacion/anuncios/) page. At research time it listed five dated posts, 2023-06-19 through 2025-04-14, including an amianto inventory notice, an electoral census, an ordinance approval and an employment program. This appears to be a small editorial archive, distinct from the current e-sede board, rather than a second full notice-board system. Its page has no page controls or archive link in the rendered public listing. The website's [Tablón de anuncios link](https://www.polopos.es/ayuntamiento/tablon-de-anuncios-00001) points back to the e-sede board. The separate editorial archive is recorded here for discovery and is not merged into the capture; no verified evidence identified it as a complete official gazette or a mirror of the e-sede board.

No dedicated municipal gazette or municipal-only archive hosted by Diputación de Granada was found. The [Boletín Oficial de la Provincia de Granada](https://bop.dipgra.es/) is a general provincial gazette and is outside this municipal capture. Independent procurement feeds are also outside scope. The official site's [Perfil del contratante](https://www.polopos.es/ayuntamiento/perfil-del-contratante/) is useful for procurement coverage but is separate from the notice board.

### Live capture

Ran `municipio.anuncios_runner.update` with the provided local Python environment and `manifest._output_dir` set to the workspace `evidence/` directory. The captured files are `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

- Result: `status=ok`, 27 records, `truncated=false`, state `complete=true`.
- Pages: first board page plus one “Mostrar más” continuation (one click); 27 records deduplicated by stable Gestiona IDs.
- Dates explicitly provided by the board: all 27 have publication dates, spanning 2014-04-09 through 2026-12-04. The board did not provide an end date for these records.
- Original categories: Empleo Público (13), Anuncios (8), Ordenanzas y reglamentos (6).
- Original procedures retained: Selecciones de Personal y Provisiones de Puestos (11), Subvenciones Solicitadas a Otra Administración (4), Aprobación o Modificación de Ordenanza Fiscal Reguladora (3), Acceso a la Información Pública (2), Procedimiento Genérico (2), and six other individually retained procedures.
- Fields preserved include original title, category, procedure, description, expediente where present, publication date, stable ID, and official preview-document URL. No coordinates or dates absent from the source were added. Attachments are linked through each official preview document where available.
- All new records remain `clase: pendiente` for the shared classification pipeline.

The public read succeeded and showed a nonempty board. No failed pages or page cap were encountered. The separate five-item municipal website “Anuncios” archive is a distinct, finite editorial listing as described above; it is not represented as a mirror of the e-sede board. Research/browser access to some site detail URLs was unavailable, so no additional records or metadata were inferred from those pages.

## Planning, licenses, and schedule

The municipal website exposes an informational [Plan de ordenación urbana page](https://www.polopos.es/ayuntamiento/plan-de-ordenacion-urbana/) but no reliable public feed or verifiable project/expediente inventory was found. `proyectos.enabled` is therefore `false`; notice-board items about planning remain in the all-subject announcement capture. This does not claim that planning instruments do not exist. `licencias.enabled` and `schedule.enabled` remain false, and `geocode.jitter_missing` is false.

Identity is configured as INE `18162`, province Granada, comunidad autónoma `andalucia`.

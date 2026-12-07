# Páramo del Sil — INE 24110

## Official sources

- [Municipal electronic headquarters](https://paramodelsil.sedelectronica.es/) — the official website links to this Gestiona site. Its root URL redirects in a loop when fetched directly; this does not affect the board endpoint below.
- [Municipal notice board](https://paramodelsil.sedelectronica.es/board/) — publicly readable Gestiona board. The shared `municipio.gestiona_board.read_board` reader follows its “Mostrar más” Wicket requests and gathers all currently exposed rows. The board does not expose a distinct public past-notices archive control; the capture is the full currently exposed board, not a reconstruction of removed historical notices.
- [Municipal site — Ordinances](https://paramodelsil.es/ordenanzas) — official thematic list of ordinances, useful as a legal-publication reference. It is not a second general notice-board feed, so it is not mixed into the current board capture.
- [Municipal site — Urban planning rules and plans](https://paramodelsil.es/normas-urbanisticas) — links to municipal planning rules and plans. These are reference documents, not a public feed of current planning projects or proceedings.
- [Official municipal planning-rules PDF](https://www.paramodelsil.es/fotos/1505985446_NPae.pdf) — historic Normas Urbanísticas, explicitly marked as definitive approval document, October 2003. No current project feed or dependable register of planning proceedings was verified, therefore `proyectos.enabled: false`.
- The site also links the [contractor profile](https://paramodelsil.sedelectronica.es/) through the municipal headquarters. The independent procurement service and the general [Boletín Oficial de la Provincia de León](https://bop.dipuleon.es/) are outside this municipal-board capture; no municipal-specific BOP archive was verified.

## Live board capture

Read-only live capture verified on 2026-12-06 using the project’s shared Gestiona reader and the configured official board URL. It made 3 page requests total: the initial board and 2 “Mostrar más” requests (`clicks: 2`). The final page hid the continuation link; result: 23 unique notices and `truncated: false`. All pages were read successfully. Evidence produced by the requested local `anuncios_runner.update` is in the supplied evidence directory as `anuncios.jsonl` and `anuncios_state.json`.

All 23 rows have a documented publication date, ranging from 2024-04-17 to 2026-12-04. Records retain the official title, preview-document URL, expediente, procedure, category, description, and publication date; no end date or attachment URL was exposed in the board row. Original categories: 12 “Empleo Público”, 8 “Anuncios”, 2 “Bandos”, and 1 “Ordenanzas y reglamentos”. Original procedures: 14 “Subvenciones Solicitadas a Otra Administración”, 2 “Procedimiento Genérico”, 2 “Disposiciones Normativas”, and one each for “Selecciones de Personal y Provisiones de Puestos”, “Certificados o Informes”, “Padrón Fiscal”, “Aprobación o Modificación de Ordenanza Fiscal Reguladora”, and “Fiestas”. A spot check includes the non-urbanism public notice “BANDO OCUPACIÓN ILEGAL VIA PUBLICA” (2026-12-03) and a fiscal collection notice (2026-10-02). No subject, category, or date filtering is applied.

The public board shows the exposed/current set and pagination but no historical archive interface. It therefore cannot establish coverage of notices already removed from the board. The municipal ordinance list remains a useful topical official publication reference but does not claim to be a comprehensive historical notice mirror.

## Validation

- `python -m unittest municipio.test_paramo_del_sil`: deterministic tests cover a non-urbanism notice with metadata and a two-page response.
- Live local capture uses the required Python environment and `municipio.anuncios_runner.update` with `manifest._output_dir` set to the supplied evidence directory. No external writes or database sync are performed.

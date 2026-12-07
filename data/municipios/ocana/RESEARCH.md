# Ocaña — research and capture coverage

## Official sources

- **Active municipal notice board (Gestiona):** https://ocana.sedelectronica.es/board/ — configured in `anuncios.board_url` and read with the shared `municipio.gestiona_board` reader. The public page links each notice to its document preview, and the reader preserves the source title, original procedure and category, description, expediente, publication date, stable document ID and preview URL.
- **Municipal website “Edictos” page:** https://ocana.es/documentos/edictos — checked as a possible official mirror/archive. On 2026-12-07 it contained no notice rows. Its official RSS feed, https://ocana.es/taxonomy/term/28/feed, returned an empty channel on the same check. The page links back to the Gestiona board. Raw page and feed responses are preserved under `evidence/`.
- **Useful separate municipal pages:** the municipal portal links to the e-Office and its [contractor profile](https://ocana.sedelectronica.es/contractor-profile-list). The contractor profile is a separate procurement service, so it is not included in the notice board capture. The [Boletín Oficial de la Provincia de Toledo](https://bop.diputoledo.es/) is a general provincial gazette, not a dedicated Ocaña issue archive; it is outside this municipal capture.

## Live capture

The requested `municipio.anuncios_runner.update` capture ran on 2026-12-07 local time with `manifest._output_dir` set to the supplied `evidence/` directory.

- Board URL: https://ocana.sedelectronica.es/board/
- Result: `status=ok`, 9 notices, 0 “Mostrar más” clicks, `truncated=false`, `complete=true`.
- Pages visited: the board's first page only; the live page exposed no further-page control. The shared reader is configured to follow Gestiona's Wicket “Mostrar más” pagination when present.
- Available per notice: title, description, expediente, procedure, original category, document preview URL, stable Gestiona document ID, and explicit publication date. No end dates or attachment links were exposed in the board rows. The published date values ranged from 2025-01-14 to 2026-12-04. Original categories present: `Anuncios` (7), `Empleo Público` (2). Procedures present: `Selecciones de Personal y Provisiones de Puestos` (5), `Certificados o Informes` (2), `Fiestas` (1), and `Procedimiento Genérico` (1).
- Records included all exposed subjects, including employment, V.P.O./accessible housing, a noise-level decree, and jury-candidate publication; no subject filters were applied. All nine are left `pendiente` for downstream classification.
- The Edictos web archive and RSS feed were both accessible and empty on the check date. They are useful to recheck if the municipal site starts publishing there; the currently populated official list is the Gestiona board. No historical archive control was exposed on that board page.

## Planning and other datasets

Planning notices published in the active board are included in `anuncios` with every other subject. Research did not establish a separate, maintained municipal planning inventory/feed with project records, so `proyectos.enabled=false`; this is not a claim that Ocaña has no planning activity. No reliable public issued-licence register was verified (`licencias.enabled=false`). No verified municipal schedule feed was found (`schedule.enabled=false`).

The municipal homepage also links to the separate contractor profile and provincial gazette. Neither is a dedicated municipal notice board/issue archive; notices in those unrelated feeds are not treated as missing board coverage.

## Evidence and validation

`evidence/anuncios.jsonl` and `evidence/anuncios_state.json` are the live runner output. The fetched Gestiona page, municipal Edictos page and Edictos RSS response are retained in `evidence/ocana_gestiona_board.html`, `evidence/ocana_edictos.html` and `evidence/ocana_edictos_feed.xml`. Deterministic unit tests cover retention of a non-urbanism notice and following a second Gestiona page.

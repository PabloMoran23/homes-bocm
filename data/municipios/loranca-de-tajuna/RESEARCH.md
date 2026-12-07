# Loranca de Tajuña — municipal source research

## Notice sources and capture

- **Official electronic notice board (Gestiona):** <https://lorancadetajuna.sedelectronica.es/board/>. The public page exposed a `Mostrar más` control and the standard Wicket-backed Gestiona table. Capture uses the shared `municipio.gestiona_board.read_board` reader, including its session-aware pagination. The live run visited the initial listing and made one paging request (2 board pages total), yielding 10 distinct current notices. The reader reached the end without truncation.
- **Official municipal archive:** <https://loranca.org/ayuntamiento/anuncios-bandos-y-edictos/>. The page exposes all 76 archive cards in one HTML response (one page; no additional archive pagination was present). Cards include the original heading, posting date, excerpt, archive category/filter and a linked official document or municipal article. All 76 dates were explicit and parsed to ISO dates. The source categories include `anuncios-bandos-y-edictos` and `anuncios-bandos-y-edictos noticias`; both are retained without filtering.
- These sources were unioned in `read_anuncios`. The local live capture produced **86 records** (10 Gestiona + 76 archive), with 86 stable unique IDs and no exact duplicates. `anuncios_state.json` reports `complete: true`, one Gestiona paging click, and 86 rows. All captures remain `clase: pendiente` for downstream classification.

## Metadata observed

In the live capture, all 86 entries have a title, description/excerpt, category and documented publication date. Publication dates range from **2011-06-01** to **2026-11-30**. The 10 Gestiona entries additionally expose expediente, procedure and category; some also include the original document description. Archive records link to source documents or individual municipal article pages. IDs use the Gestiona document UUID or a stable hash of the archive URL.

## Coverage limits and related sources

- Both notice lists were publicly readable on 2026-12-06. The custom reader marks the result truncated if either feed fails, and keeps records from the other accessible feed. Historical archive cards are included regardless of their subject/category. The archive is a public list, not a way to enumerate unrelated pages on the entire municipal website.
- The general **Boletín Oficial de la Provincia de Guadalajara** is not captured: it is a separate provincial gazette, not a dedicated Loranca municipal board. It can be consulted at <https://boletin.dguadalajara.es/boletin/>. Likewise, the electronic seat links a separate procurement service; it is outside this municipal notice capture. These may be useful for their own publication purposes but are not omitted municipal board feeds.
- The official municipal site links to urbanismo information, but research did not verify a reliable, enumerable planning/project feed or a public project inventory. Therefore `proyectos.enabled: false`. Licences remain disabled because no complete public register of granted licences was verified; schedule remains disabled and missing-coordinate jitter is off.

## Verification

- `python -m unittest municipio.test_loranca_de_tajuna`: 3 tests pass, including a non-urbanism notice, multi-page Gestiona pagination and the public archive date/link parser.
- Live local capture: `municipio.anuncios_runner.update` with `manifest._output_dir = evidence/` returned `status: ok`, 86 rows, 1 click, `truncated: false`.
- Evidence files: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

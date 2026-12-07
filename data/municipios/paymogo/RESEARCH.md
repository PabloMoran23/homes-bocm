# Paymogo — INE 21057

## Official notice sources

- Current municipal electronic seat and board: https://paymogo.sedelectronica.es/board/ .
  The seat landing page https://paymogo.sedelectronica.es/info.0 identifies the
  Tablón de anuncios and links the current notices. The board is Gestiona; its
  rows expose the document preview, title, expediente, procedure, original
  category, description and publication date. Capture uses the shared
  `municipio.gestiona_board.read_board` reader without subject, category or date
  filters.
- Municipal website: https://www.paymogo.es/es/ . Its archive of official
  publications includes categorized documents such as ordinances at
  https://www.paymogo.es/es/ayuntamiento/publicaciones-oficiales/Ordenanzas-Reguladoras/.
  These are static documents rather than a second current announcement list.
- A municipal article from 2019 links the former G-Tablón at
  https://sede.paymogo.es/moad/Gtablon_web-moad/bandejaAnuncios.htm?cid=56 . The
  link was tried read-only, but TLS negotiation fails with `DH_KEY_TOO_SMALL`.
  Search of the official municipal website found that historical reference, but
  no supported archive endpoint or current second list. The legacy system is
  therefore a documented historical-source limitation; no TLS bypass or
  alternate-host workaround was used.
- The general BOP de Huelva, BOJA, and standalone procurement service are not
  dedicated Paymogo boards or municipal issue archives and are outside this
  capture. They may be useful for legal publications; for example the BOJA has
  a 2025 Paymogo planning notice at
  https://www.juntadeandalucia.es/boja/2025/179/51 . This is not treated as a
  verified municipal planning feed.

## Live capture

On 2026-12-06, `municipio.anuncios_runner.update` ran against the manifest with
`manifest._output_dir` set to the workspace `evidence/` directory. It visited
`https://paymogo.sedelectronica.es/board/` (one initial board request, zero
pagination requests) and emitted 15 notices. The board response had no “Mostrar
más” control; the shared reader returned `truncated=false`, and state records
`complete=true`. Evidence is preserved in `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json`.

All 15 rows have titles, stable Gestiona document IDs, absolute preview URLs,
procedure, category, description and expediente values. All 15 had an explicit
publication date. Available dates range from 2025-02-13 to 2026-12-04. Original
categories: Anuncios (8), Empleo Público (5), Presupuesto (1), and Ayudas y
Subvenciones (1). The capture includes non-urbanism material, including
`ANUNCIO CONVOCATORIA JUNTA DE GOBIERNO LOCAL` and an employment notice; no
category or keyword filtering is applied. Attachment links are represented by
the official document preview URL exposed for each row; attachment documents
were not separately fetched.

This is the complete current active list returned by the accessible Gestiona
board at capture time. It does not reconstruct notices previously removed from
that board. The former MOAD G-Tablón access problem above is the only identified
official-source gap. No municipal planning publication feed with a reliable,
enumerable list of plans/projects was verified; existing planning documents and
individual BOJA publications do not form such a feed, so `proyectos.enabled` is
false. Licences and schedule capture are disabled; missing-coordinate jitter is
false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_paymogo`: 3 tests pass. Tests cover a non-urbanism
  notice and shared-reader pagination/deduplication with multiple pages.
- Live `anuncios_runner.update`: `status=ok`, 15 rows, 0 clicks,
  `truncated=false`; all rows have `clase=pendiente`.

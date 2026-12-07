# Viver — INE 12140

Research and live capture performed 2026-12-06 using public, read-only HTTP
requests. The municipal notice capture is complete for the accessible official
Gestiona board and returned a real notice. This does not claim that unrelated
provincial publications are part of the municipal board.

## Notice sources

- Official municipal e-sede board: <https://viver.sedelectronica.es/board/>.
  The homepage and the board identify this as Viver's Gestiona e-sede. Direct
  GET returned HTTP 200. One board page was visited; the page contained one
  notice and no “Mostrar más”/pagination control, so the shared Gestiona reader
  made zero AJAX clicks and reported `truncated: false`, `complete: true`.
- The board exposed a current notice with ID
  `gestiona-0d85701f63ecac6aa122`, title “DECRETO 2026-0138 [Resolución de
  Alcaldía]”, publication date `2026-12-02`, expediente `220/2026`, category
  “Anuncios”, and procedure “Selecciones de Personal y Provisiones de Puestos”.
  Description: “RESOLUCIÓN ALCALDÍA APROBACIÓN DEFINITIVA BOLSA EMPLEO AUXILIAR
  ADMINISTRATIVO/A AYTO VIVER”. The row links to the official document preview:
  <https://viver.sedelectronica.es/preview-document/d07a7c7f-600e-48ac-aa73-b163f9b203fb>.
  The preview confirms a PDF with an embedded viewer and a download control. No
  publication-end date is displayed in the board row. Capture preserves the
  official preview URL; dates not shown are left absent.
- A separate official municipal website page is titled “Bando”:
  <https://viver.es/bando/>. Its exposed content is the website's general
  chronological posts/events feed, not a legal-notice list, and it has no
  dedicated notice archive or notice metadata. It was therefore recorded as a
  useful municipal information link, not merged into the official e-sede board.
- No archive link was exposed on the Gestiona board page. The board may expose
  only currently published items; historical notices not present on its public
  list are not claimed as captured. The municipal transparency portal and its
  employment, legal, subsidy, contracting and urbanism sections provide
  reference material, not another municipal notice-board listing. The general
  BOP and independent procurement service are not included in this capture.

## Planning output

- Municipal PGOU index: <https://viver.es/pgou/>. The page lists the municipal
  PGOU and its planning and management fichas.
- The direct official signed fichas PDF was independently checked at
  <https://viver.es/archivos-grandes/PGOU-Viver/fichas/PGOU%20VIVER%202018%20-%20FICHAS%20DE%20PLANEAMIENTO%20Y%20GESTION_firmado.pdf>
  (HTTP 200, `application/pdf`, `%PDF-1.6` signature). Its signed approval
  metadata identifies definitive CTU Castellón approval on `2018-06-28`.
- Coverage is deliberately limited to this verified municipal general plan.
  The PGOU index's visible “Fichas de planeamiento y gestión” label currently
  links to an informative-memory PDF rather than to the signed fichas PDF; the
  adapter detects that the heading is present and validates the separately
  reachable direct PDF. The index does not expose a reliably structured,
  exhaustive feed of subsequent modifications or individual projects. The
  record has no verified geometry, so coordinates remain null and
  `publication_ready` is false. Do not interpret it as a complete change log.

## Evidence and validation

- `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` were written by
  `municipio.anuncios_runner.update` with the manifest output directory set to
  `evidence/`. Result: `status=ok`, 1 notice, 0 pagination clicks,
  `truncated=false`, complete snapshot. The single row is pending downstream
  classification and retains its published category and procedure.
- `evidence/viver_board_source.html` preserves the raw official board response;
  `evidence/viver_notice_preview.html` preserves the document preview;
  `evidence/viver_pgou_source.html` preserves the municipal planning index;
  `evidence/proyectos.jsonl` records the verified PGOU output.
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_viver`
  passed all 3 tests, covering a non-urbanism employment notice, stable
  multi-page Gestiona capture, planning metadata and a live local runner capture.

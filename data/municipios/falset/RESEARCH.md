# Falset — INE 43055

## Official notices

- Municipal electronic office: https://falset.eadministracio.cat/info.0
- Official public notice board: https://falset.eadministracio.cat/board/
- Municipal website and link to the electronic office: https://www.falset.org/
- The office also links its public procurement profile at
  https://contractaciopublica.gencat.cat/ecofin_pscp/AppJava/cap.pscp?reqCode=viewDetail&idCap=35078270.
  This separate procurement service is mentioned for reference and is not included
  in the notice capture. General BOPT issues are likewise outside this municipal
  board capture.

The official electronic office identifies itself as Falset's municipal office and
labels `/board/` “Tauler d'anuncis.” Its rows expose a municipal preview-document
URL, expediente, procedure, original category, description and publication date.
This is a Gestiona board, so `anuncios.enabled: true` and its official board URL
use the shared `municipio.gestiona_board` reader. It captures all categories and
leaves new notices `pendiente` for subsequent classification.

## Live capture and coverage

Live read performed 2026-12-06 through `municipio.anuncios_runner.update`, with
`manifest._output_dir` set to the requested local `evidence/` directory.

- Pages visited: `https://falset.eadministracio.cat/board/` (HTTP 200, 36,577
  bytes); one board listing page. The official home `/info.0` redirected in a loop
  when fetched directly; its public navigation/search-indexed content identifies
  this board. No authentication or access-control workaround was used.
- Pagination: 0 “Mostrar més” requests; the returned listing contained 7 rows and
  no next-page control. No separate public archive link or archive list was
  exposed by the board page or official office navigation inspected. Therefore
  this capture covers the complete listing exposed by the live board, but the
  office does not expose a verifiable historical archive through the inspected
  public pages.
- Result: `status: ok`, 7 notices, `clicks: 0`, `truncated: false`, 7 rows in
  `evidence/anuncios.jsonl`; state reports `complete: true`.
- Every row has an explicit publication date, expediente, procedure, original
  category, description and official document-preview URL. Categories include
  `Anuncis`, `Ordenances i reglaments`, and `Urbanisme`. Dates span
  2026-10-30 through 2026-12-01. The list includes both employment notices and
  municipal ordinance/planning notices; no subject filter was applied. No end
  dates or attachment links are emitted by the board listing.
- IDs use the shared reader's stable source-host plus document-UUID identity.
  The duplicate-looking planning entries have separate official UUIDs and are
  retained as separately published board records.

No reliable separate municipal planning/project inventory was verified, so
`proyectos.enabled: false`. Planning publications that appear on the board remain
captured as notices. No granted-licence feed was verified; licences and scheduled
ingestion stay disabled, and missing-coordinate jitter is false.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m
unittest municipio.test_falset` passes. Tests cover a non-urbanism notice and
reader traversal to a second page using deterministic injected HTML responses.

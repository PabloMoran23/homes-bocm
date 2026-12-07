# Olesa de Bonesvalls source research

Capture reviewed on 2026-12-06. Official primary sources were read anonymously
over HTTPS (except the Generalitat MUC endpoint, which remains HTTP).

## Municipal notices

- Official electronic office and notice board: <https://olesadebonesvalls.eadministracio.cat/board/>.
- The board is an esPublico Gestiona `AdvertisementBoardListPanel`; the shared
  `municipio.gestiona_board.read_board` reader is configured in the manifest.
- Live `anuncios_runner.update` completed with 8 notices, 0 “Mostrar más”
  requests, `truncated: false`, and state `complete: true`. All 8 rows exposed
  on the board were retained, including employment, council, fiscal calendar,
  subsidies, contracts and other notices. No subject, category or date filters
  were applied. The source exposed a publication date for every row, from
  2026-10-02 through 2026-12-02; it exposed no end date. Procedure, original
  category, description, file number and preview-document URL were present and
  retained where supplied by the source.
- The active board page has no archive/history control or further-page control
  in the captured response. Accordingly, the capture covers all notices
  currently exposed by that official board, not prior notices no longer exposed
  there. Evidence: [`board-initial.html`](../../../evidence/sources/board-initial.html),
  [`anuncios.jsonl`](../../../evidence/anuncios.jsonl), and
  [`anuncios_state.json`](../../../evidence/anuncios_state.json).
- The municipal portal's “Publicacions oficials” links point to the general
  BOPB and DOGC. No dedicated Olesa municipal gazette or issue archive was
  identified there; the general provincial and regional gazettes are outside
  this municipal-board capture scope. Some board items themselves link to
  documents hosted by Gestiona, and those direct municipal mirror links are
  included in the capture.

## Planning, licences and useful official links

- The official Urbanisme page is
  <https://www.olesadebonesvalls.cat/ajuntament/informacio-oficial/urbanisme?lang=ca>.
  It links to the Generalitat MUC/RPUC planning viewer at
  <http://ptop.gencat.cat/muc-visor/AppJava/home.do?municipi=08146&set-locale=ca>.
  The viewer response was fetched successfully and identifies municipality
  `08146`, but exposes a map consultation interface rather than a reviewed,
  enumerable municipal project inventory. No reliable project feed with
  document-level municipal project records was verified, so `proyectos.enabled`
  is false. This does not affect the independent notice capture above.
- No reliable public register of granted works or activity licences was
  identified; application forms and general procedure descriptions are not a
  register, so `licencias.enabled` is false.
- Useful separate publication references are the municipal portal's BOPB and
  DOGC links, and the MUC viewer. They are not configured as additional notice
  sources because neither is a dedicated municipal board/archive.

## Evidence and validation

- Retrieved source pages are preserved under `evidence/sources/`:
  `board-initial.html`, `urbanisme.html`, and `muc-viewer.html`.
- Live capture output was written by `municipio.anuncios_runner.update` with
  `manifest._output_dir` set to `evidence/`.
- Parser tests use deterministic fixture pages and verify a non-urbanism fiscal
  notice and shared-reader pagination/deduplication. Command:
  `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_olesa_de_bonesvalls`.

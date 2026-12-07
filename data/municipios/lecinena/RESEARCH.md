# Leciñena — INE 50137

## Notice sources reviewed

- Official municipal electronic office: https://lecinena.sedelectronica.es/ — the
  portal menu identifies a public “Tablón de anuncios”. The legacy `/info.0`
  URL currently redirects in a loop; the portal root and dedicated board work.
- Official municipal board: https://lecinena.sedelectronica.es/board/ — HTTP 200
  on 2026-12-06. It is a Gestiona `AdvertisementBoardListPanel`, with public
  document preview links and columns for document, expediente, procedure,
  category, description, and publication date. There was one current row and no
  “Mostrar más” control, so one listing page was visited. No archive/history
  control or separate municipal archive listing was exposed in the board or the
  portal menu. The shared reader captures the currently exposed board; it cannot
  recover historic notices that the office no longer exposes there.
- Dedicated board mirror: no separate municipal mirror was found. The municipal
  board itself is hosted at the official Gestiona municipal subdomain.
- Useful separate feeds, outside this municipal-board capture: the general
  BOPZ (`https://bop.dpz.es/`) and the independent national procurement platform
  (`https://contrataciondelestado.es/`). Neither is treated as a municipal board
  mirror or merged into the notice capture.

The official site currently exposes a non-urbanism notice, **PROGRAMA JOVEM
2026**, at
https://lecinena.sedelectronica.es/preview-document/a3c42f80-45c8-4f21-8aec-f533468dcfe1.
The board gives expediente `149/2026`, procedure `Subvenciones Solicitadas a Otra
Administración`, category `Anuncios`, and publication date `2026-09-09`. Its
description says it is an employment-youth project for environmental
improvement, building maintenance and support for public events, with EU
financial assistance. No end date or separate attachment URL was listed.

## Planning and licences

The official SIUa portal describes a regional planning viewer at
https://idearagon.aragon.es/SIUa/visor and the Government of Aragón planning
information system at https://www.aragon.es/urbanismo/siua. The official BOPZ
record for the Leciñena PGOU is
https://www.boa.aragon.es/cgi-bin/EBOA/BRSCGI?CMD=VEROBJ&MLKOB=934152611010.
The 2016 notice identifies the consolidated PGOU and its norms, while a 2026
Government of Aragón publication confirms the current planning instrument and
the norms publication in BOPZ no. 260 on 2016-11-11. These are useful official
planning references, but no reliable machine-readable project feed with
extractable municipal project records was verified. Therefore
`proyectos.enabled: false`; no project records or geometry are fabricated. No
public granted-licence register was verified, so `licencias.enabled: false`.

## Implementation and live coverage

`LecinenaAdapter` uses `municipio.gestiona_board.read_board` with
`anuncios.enabled: true` and the official `/board/` URL. It uses no date,
category, or keyword filters. IDs use the shared reader's stable identity based
on the municipal Gestiona host and official document UUID. Captures preserve
the source URL, title, explicit dates, expediente, category, procedure,
description, and any available source attachments. Every notice is left
`pendiente` for later classification.

Live local run on 2026-12-06 used `municipio.anuncios_runner.update` with
`manifest._output_dir` set to this workspace's `evidence/` directory. Result:
`status=ok`, 1 notice, 0 pagination clicks, `truncated=false` and
`complete=true`. Evidence is in `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json`. The one observed notice has publication date
`2026-09-09`; the explicit category/procedure and document metadata are recorded
above and in JSONL. Completeness means the currently exposed board listing was
read to its end; it does not imply a historical archive, which the portal did
not expose.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
-m unittest municipio.test_lecinena` passes 2 tests. Tests cover a non-urbanism
notice with source metadata and a two-page “Mostrar más” traversal with stable,
deduplicated IDs.

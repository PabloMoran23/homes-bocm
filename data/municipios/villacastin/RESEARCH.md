# Villacastín — INE 40225

Verified live on 2026-12-06. The public official municipal notice board is the
Gestiona board at <https://villacastin.sedelectronica.es/board/>. It was read
with the shared `municipio.gestiona_board.read_board` reader, with no category,
subject or date filters.

## Notice sources reviewed

- <https://villacastin.sedelectronica.es/board/> — HTTP 200. This is the
  dedicated official municipal board. The live response listed four notices;
  the reader saw no “Más publicaciones” pager on this board (0 clicks) and
  returned `truncated: false`. The page exposes a search field, but no public
  historic/expired-notice archive or separate issue archive was exposed.
- <https://villacastin.sedelectronica.es/> — official sede entry point; its
  homepage presents a shortened “Tablón de anuncios” block. The board above is
  the dedicated, full listing page.
- <https://www.villacastin.es/tablon-de-anuncios> — HTTP 200. This separate
  municipal website page has no published notice rows or notice-document links
  in its rendered response; it does not add another extractable notice list.
- <https://villacastin.sedelectronica.es/transparency> — HTTP 200. This is the
  transparency portal with subject-specific disclosure sections, not a second
  notice board. Its urbanism disclosures and file archive were reviewed for
  planning coverage below.
- <https://www.villacastin.es/perfil-del-contratante> links to the independent
  public-sector procurement profile. It is useful for procurement research but
  is not included in this municipal-board capture. The general Segovia BOP and
  BOCYL are also separate gazettes, not dedicated Villacastín boards or issue
  archives, and are outside this capture.

## Live capture

The requested `municipio.anuncios_runner.update` run used the manifest with
`manifest._output_dir` set to the supplied evidence directory. It completed
successfully on 2026-12-06: 4 rows, 0 pagination clicks, complete state, and all
4 rows marked `clase: pendiente` by the shared pipeline. The evidence files are
`evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The source gave category `Anuncios` on all four records. It exposed title,
description, procedure, expediente, publication date and an official
`preview-document` link. The available notice dates and expediente metadata
were:

| Source date | Title | Procedure | Expediente |
| --- | --- | --- | --- |
| 2026-11-23 | Anuncio Tablón de Anuncios_REDEXIS | Licencias Urbanísticas | 375/2026 |
| 2026-07-22 | Obtención de Certificado Digital_Ayuntamiento de Villacastín | Procedimiento Genérico | 489/2026 |
| 2026-06-04 | TESTAMENTO VITAL_1 | Procedimiento Genérico | 489/2026 |
| 2026-06-04 | TESTAMENTO VITAL_2 | Procedimiento Genérico | 489/2026 |

The certificate notice and the two testamento notices demonstrate that capture
is not filtered to urbanism. Source IDs are derived from the Gestiona document
UUID and sede host. Dates are source dates, not capture-time estimates.

The board response was readable and complete for its exposed listing. No
historic archive was offered, so this capture does not claim withdrawn or
expired records absent from the live board. No additional municipal mirror or
archive was found. The homepage's short preview is not treated as an additional
source. Procurement and general gazette feeds are intentionally not counted as
missing municipal board coverage.

## Planning, licences and scheduling

The official <https://www.villacastin.es/urbanismo> page (HTTP 200) states that
the municipality manages urban-planning case files and lists case types. Its
document folder contains application forms plus older planning files such as
“Modificacion NUM 1-2015”, “Modificación Puntual” and “PROYECTO DE ACTUACION
POR COOPERACION”. It does not expose a coherent, current project register with
case identities, phases or explicit dates; the folder is a document archive,
not a reliable project feed. Accordingly `proyectos.enabled: false`; the
planning files remain available at the source URL for future research, and the
notice-board capture remains separate. No public register of granted licences
was verified (`licencias.enabled: false`). Scheduling is disabled and missing
coordinates are not jittered.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villacastin` — 2 tests passed. Tests cover a non-urbanism notice, source fields and ISO date parsing, plus a deterministic two-page Gestiona fixture with complete pagination.
- Live `anuncios_runner.update` — `status: ok`, 4 rows, 0 clicks, `truncated: false`; evidence saved under `evidence/`.

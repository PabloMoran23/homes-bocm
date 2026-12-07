# Senyera — INE 46227

Research and live capture completed 2026-12-06. Public read-only sources only.

## Municipal notices

- Official electronic office: <https://senyera.sedelectronica.es/>. The portal
  navigation exposes **Tauler d'anuncis** at
  <https://senyera.sedelectronica.es/board/>. The root route produced a redirect
  loop in the direct HTTP client, while the official board route returned HTTP
  200 and was readable without authentication.
- The board is a single official list with columns for document, expediente,
  procedure, category, description and publication date. Its current response
  exposed two notices, no “show more” control and no archive/history link. The
  shared Gestiona reader visited one page, made zero pagination clicks and
  returned `truncated: false` / `complete: true`.
- Live notices captured (source dates are explicitly shown by the board):

  | Published | Title | Procedure | Category | File |
  | --- | --- | --- | --- | --- |
  | 2026-12-03 | Anuncio información pública construcción en suelo no urbanizable, ocupación de vías pecuarias, correspondientes a una central fotovoltaica denominada «PALMA SOLAR» y su infraestructura de evacuación | Licencias de Actividad | Anuncis | 544/2026 |
  | 2026-11-26 | ANUNCI APROVACIÓ PROVISIONAL PRESSUPOST 2027 | Elaboració i Aprovació del Pressupost | Anuncis | 417/2026 |

  Both records retain their official preview-document URL, source title,
  expediente, procedure, category, description and ISO publication date. The
  preview-document page offers “Descarregar una còpia”; the stable preview URL
  is retained as the document link in each record. No closing dates were shown.
- Other exposed navigation includes the transparency portal and the profile of
  the contracting authority at
  <https://senyera.sedelectronica.es/contractor-profile-list>. The contracting
  profile is a separate procurement service, not another municipal notice
  board, so it is not included in this capture. The general provincial BOP is
  also a separate publication archive at <https://bop.dival.es/>, not a
  dedicated Senyera board or issue archive. No additional municipal board
  mirror or public historical archive was exposed by the official portal.

## Planning inventory

- The Generalitat Valenciana's official page [Planeamiento urbanístico vigente](https://mediambient.gva.es/es/web/urbanismo/registro-autonomico-de-instrumentos-de-planeamiento-urbanistico)
  links to its current planning register. Senyera is available in the public
  register at
  <https://mediambient.gva.es/auto/urbanismo/reg-planeamiento/4%20VALENCIA/46227%20SENYERA/>.
- The live read visited 39 directory-index pages: the municipality index, both
  section indexes, and each instrument's document indexes. It found 8
  instruments and retained 129 official document links:

  | Register ID | Register title | Register section | Documents |
  | --- | --- | --- | ---: |
  | 46227-1000 | NNSS 1988-0371 | P. General | 9 |
  | 46227-1001 | NNSSMOD RES. MURILLO 1994-0055 | P. General | 10 |
  | 46227-1002 | NNSSMOD Z. CENTRO 1999-1185 | P. General | 4 |
  | 46227-0010 | HOMOPP APU1 1997-0386 | P. Diferido | 7 |
  | 46227-0020 | HOMOPP SUH 1998-1533 | P. Diferido | 15 |
  | 46227-0030 | HOMOPP SUH-2 2001-1220 | P. Diferido | 31 |
  | 46227-0040 | HOMOPP SUH-1 2005-0410 | P. Diferido | 35 |
  | 46227-0050 | HOMOPRI UE NORTE 2005-0440 | P. Diferido | 18 |

- These are official planning instruments, not notices from the active board.
  They are emitted in the normal `proyectos` output separately from notices.
  The index provides a register identifier, title, section and document links;
  it does not provide explicit publication dates or instrument geometry.
  Year-like strings within register titles/identifiers were not converted to
  dates, and coordinates were not inferred. Records are therefore marked
  `publication_ready: false` with null geometry.

## Capture, evidence and limits

- The live notice capture ran through `municipio.anuncios_runner.update` with
  `manifest._output_dir` set to this job's `evidence/`. It wrote 2 notices and
  state `complete: true`; both new records are `clase: pendiente`.
- Evidence files: `evidence/senyera-board-source.html`,
  `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`,
  `evidence/proyectos.jsonl`, and the 39 source snapshots indexed by
  `evidence/planning-indexes/sources.json`.
- The current board read is complete for the list it exposes. It only shows
  current notices and offers no historical archive, so this adapter does not
  claim historical notice coverage. No page failure or pagination cap occurred.
- `licencias.enabled` and `schedule.enabled` remain false. There is no verified
  public register of granted municipal licences. Geometry jitter is disabled.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_senyera`
  passed all 4 tests, including non-urbanism notice parsing, simulated multi-page
  Gestiona pagination, stable project IDs, source document links and no inferred
  dates.
- Live board capture: 2 notices, one board page, zero pagination clicks,
  complete.
- Live planning inventory: 8 instruments, 129 document links, 39 index pages.

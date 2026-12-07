# Piera — INE 08161

## Official notice sources

- Current official electronic notice board: <https://piera.eadministracio.cat/board/>.
  The municipal portal's own **Accés al tauler d'anuncis** link at
  <https://www.viladepiera.cat/url_etauler> redirects here. The board identifies
  itself as Piera's `Seu Electrònica` and is served by esPublico Gestiona. Capture
  uses the shared `municipio.gestiona_board.read_board` reader through the Piera
  adapter, with no subject, category, or date filtering.
- The board's front page is also exposed from <https://piera.eadministracio.cat/info.0>;
  its short recent-notices section duplicates the main board and is not treated as
  a separate source.
- The municipal site documents the former **Taulell electrònic (fins el
  31/05/2024)** at <https://piera.eadministracio.cat/info.0>, linked to
  <https://tauler.seu.cat/inici.do?idens=816140003>. The old endpoint redirects to
  `https://tauler.seu-e.cat/inici?idEns=816140003` and returns only a 1.7 KB React
  application shell (`#root` is empty), not an archive list or public records.
  Its JavaScript bundle URL from the shell returns HTTP 404. This historical
  official archive is therefore inaccessible to the read-only capture and is the
  reason current captures remain `truncated`/`complete: false`.
- The transparency page at
  <https://seu-e.cat/ca/web/piera/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis>
  labels the board and points to the same e-TAULER endpoint; it does not expose a
  second, distinct announcement feed. The informational municipal page
  <https://www.viladepiera.cat/ajuntament/anuncis-edictes> similarly links to the
  current board through `/url_etauler`.
- The Piera notices that also appear in the general BOPB are not fetched from the
  general provincial gazette, and the separate Catalan procurement platform is
  not part of this municipal board capture. Their links remain useful from the
  municipal portal. Neither omission makes this dedicated board incomplete.

## Live capture

Captured with the requested local `municipio.anuncios_runner.update` call and
`manifest._output_dir` set to this workspace's `evidence/`. Result: **29 notices**
from the current board. The reader made two board requests: the initial listing
and one Gestiona “Mostrar més” AJAX request (reported as one click). There were
no pagination loops or page errors. The adapter also opened the 29 notice detail
pages to capture their public PDF preview links (29 attachments total). The
current board list was exhausted, but the old archive gap above makes the
combined municipal capture partial.

The 29 current records include **18 `Edictes`** and **11 `Anuncis`**. The original
procedure values are retained across employment selection, budget amendments,
regulations, subsidies, contracting, planning, participation, staffing, and
municipal register entries. All 29 have an explicit publication date (range
**2025-01-27 to 2026-12-04**), expediente, source description, and a linked PDF
preview attachment. No explicit end dates were present. Every record retains its
official `preview-document` URL and source document UUID, and is left pending
classification by the shared pipeline. The announcement outputs are
`evidence/anuncios.jsonl` and `evidence/anuncios_state.json`; state reports
`rows: 29`, `clicks: 1`, and `complete: false`.

## Planning output

- Municipal current planning page: <https://www.viladepiera.cat/ajuntament/ordenances-i-reglaments/urbanisme/urbanisme-normes-subsidiaries>.
  It states that after the 2018 POUM was annulled, the municipality applies the
  2005 consolidated Normes Subsidiàries. The page links the official planning
  text and the court rulings. The adapter emits one current instrument record
  with both source documents, no invented event date or coordinates, and
  `publication_ready: false`.
- The wider urbanism index at
  <https://www.viladepiera.cat/ajuntament/ordenances-i-reglaments/urbanisme>
  points to the Catalan Planning Register for all dossiers. This capture keeps
  the dedicated, verifiable municipal feed above; the Generalitat register is a
  useful additional source for individual planning files, but no municipal
  project inventory API was verified here. Project output is a current-plan
  snapshot, not an inventory of every historical modification or in-progress
  dossier.
- Planning output was captured at `evidence/proyectos.jsonl`. No public licence
  register was verified, so licences are disabled. Schedule is disabled and
  `geocode.jitter_missing` is false.

## Validation

Run with the required environment:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_piera
```

Result: **5 tests passed**. Tests cover a non-urbanism employment notice, official
PDF attachment links, planning document parsing, multi-page shared-reader
pagination, and the partial-archive flag. The live capture yielded notices and
the planning page yielded one record. Missing historical archive access is the
only identified notice-board coverage gap.

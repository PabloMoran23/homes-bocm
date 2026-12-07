# Montillana — INE 18137

Verified by public, read-only HTTP capture on 2026-12-06. Notice capture covers
the official electronic board and the municipality's separate public
`Participación → Anuncios` list. Records retain the source's dates and labels;
the shared pipeline marks them `pendiente` for later classification.

## Official announcement sources

- [Gestiona electronic notice board](https://montillana.sedelectronica.es/board/)
  — HTTP 200. This is the destination of the municipal website's featured
  “Tablón de Anuncios” link. The board table exposes document, expediente,
  procedure, category, description and publication date. “Mostrando: Todos” is
  selected. The live board had 7 rows; the shared Gestiona reader visited its
  one initial page, found no “Mostrar más” continuation, and returned
  `truncated: false` (0 AJAX clicks).
- [Municipal Anuncios list](https://www.montillana.es/participacion/anuncios/)
  — HTTP 200, one page (`totalPages=1`) with 2 `AnuncioAlhambra` records. Both
  are retained, including the housing-sale announcements. The page also embeds
  a separate news widget; those `NoticiaAlhambra` items are outside this
  announcements list and are not mixed into its capture. The parser reads the
  complete source list without filtering its announcement rows by subject,
  category or date.
- The site’s internal
  [Tablón de anuncios page](https://www.montillana.es/ayuntamiento/tablon-de-anuncios)
  returns HTTP 404 to direct requests; its working public board link goes to the
  Gestiona URL above. No second archive control or historical list was exposed
  by either working list. The board's “Todos” selector is the announcement-type
  selector, not a published-archive control.

The live union contains 9 notices: 7 Gestiona rows and 2 municipal-site rows,
with no duplicate IDs. Gestiona publication dates span 2025-01-27 through
2026-12-04; municipal-site dates are 2025-07-11 and 2026-01-30. The Gestiona
rows include source category `Anuncios`, procedure `Procedimiento Genérico`,
expedientes where published, descriptions and preview-document URLs. No end
dates were present. The municipal-site rows have category `Anuncios` and
article URLs; no expediente or procedure is published there. No date was
inferred from capture time. The primary table is a single page in this live
capture; pagination is handled by the shared reader and covered by fixture
tests simulating a continuation.

The [Boletín Oficial de la Provincia de Granada](https://bop.dipgra.es/) and
independent procurement/profile-of-contractor service are useful official links,
but their general feeds are not municipal dedicated board archives, so they
are outside this capture. Their omission is not reported as incomplete municipal
board coverage. No public historic archive was identified on the board or the
municipality's announcements list.

## Planning and other manifest settings

- [Municipal planning index](https://www.montillana.es/ayuntamiento/plan-de-ordenacion-urbana/)
  names a single document: *Normas Subsidiarias de Planeamiento (PUBLICADA
  28/01/2015)*. That index path returns 404 to direct local requests, so the
  adapter verifies the
  [official PDF](https://www.montillana.es/export/sites/Montillana/.galleries/Plan-de-Ordenacion-Urbana-Documentos/20211109_Normas-Subsidiarias-de-Planeamiento-PUBLICADA-28_01_2015.pdf)
  directly; it returned HTTP 200, `application/pdf`, and a `%PDF-` signature
  (29,992,762 bytes advertised). The project output contains one stable-ID
  planning instrument record with the explicit publication date 2015-01-28.
  No individual project inventory or geometry is exposed in this verified
  feed, so `publication_ready` is false and no coordinates are supplied.
- No reliable public register of granted licences was found; `licencias.enabled`
  is false. `schedule.enabled` and `geocode.jitter_missing` are false.
- `codigo_ine` is `18137`, province `Granada`, comunidad autónoma `andalucia`.

## Local capture and validation

- Live `municipio.anuncios_runner.update` with `manifest._output_dir` set to
  `evidence/`: status `ok`, 9 rows, one municipal-list page request, not
  truncated. The runner wrote `anuncios.jsonl` and `anuncios_state.json`.
- Planning backfill: status `ok`, one record. `evidence/proyectos.jsonl`.
- Source response evidence: `evidence/board_initial.html` and
  `evidence/municipal_notices_index.html`.
- Parser tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_montillana` — 5 tests passed, including a non-urbanism notice and a multi-page Gestiona fixture.

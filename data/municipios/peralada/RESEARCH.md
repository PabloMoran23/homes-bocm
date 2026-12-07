# Peralada — INE 17132

Verified live on 2026-12-06. The public announcement capture and parser tests completed
successfully. Captures are stored under the requested local evidence directory:
`evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

## Official announcement sources

- [Municipal notice-board page](https://peralada.org/seu-electronica/taulell-danuncis/)
  embeds the AOC e-TAULER and links the municipal public-information project pages.
- [Peralada transparency page](https://seu-e.cat/ca/web/peralada/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis)
  links e-Tauler and explicitly offers active and withdrawn notices.
- [Dedicated e-TAULER board](https://tauler.seu-e.cat/inici?idEns=1713280001) is the
  official municipal board mirror (EACAT entity code `1713280001`). Its public API is
  used without authentication. The AOC integration documentation describes the
  public entity list, detail URLs and historic retention behavior:
  [e-TAULER integration documentation](https://github.com/ConsorciAOC/e-TAULER).

Both municipal pages point to the same e-TAULER. The adapter reads the official list
API in both unfiltered states (`1` active and `2` historic), then reads each notice's
detail and public document-info endpoint. It applies no subject, category or date
filter. Each record retains the board document ID, stable source-derived ID, absolute
detail URL, source title and description, source classifications, status tags, and
explicit dates. Document download links are included when exposed by the detail API.
Those downloads are signed URLs and may expire; the accompanying absolute `source_url`
is the stable public AOC document-info endpoint that resolves the current download.
The API provided no procedure or expediente field for these notices, so neither is
invented. Original categories are kept under `categoria`.

## Live capture

`municipio.anuncios_runner.update` returned `status=ok`, `rows=616`, `clicks=25`,
`truncated=false`; `anuncios_state.json` records `complete=true`.

- List pages read: 25 total (5 active pages and 20 historic pages; 25 records/page).
- Notice detail pages read: 616; document-info pages read: 616.
- Results: 125 active and 491 historic notices, 616 unique IDs and document IDs.
- Metadata: 616 titles, descriptions, source classifications, and explicit publication
  dates; 494 notices have explicit end dates. Publication dates range from 2016-05-06
  through 2026-12-01. Every notice links one edict document. The public detail response
  did not expose a distinct procedure or expediente field.
- Detail or document failures: none. Pagination loops, caps, and failed pages: none.

The AOC documentation states that notices marked as containing personal data are
omitted from the historic board after withdrawal. The capture is complete for all
records exposed in both public states; it cannot recover notices the official archive
no longer exposes. The general [BOP de Girona](https://www.ddgi.cat/bop/) and the
separate procurement platform are not municipal-board mirrors and are outside this
capture scope.

## Planning and other feeds

The municipal notice-board page also exposes a separate section titled “Projectes
municipals en informació pública” and a section for private projects in public
information. `proyectos.enabled=true` keeps that public project inventory separate
from the announcement capture; the adapter extracts the five linked project/plan
documents from the municipal page. No approval or publication dates are stated by
that inventory parser, so dates are left empty. The page includes DDGI-hosted copies
of Peralada-specific documents; these are dedicated municipal project mirrors. No
project geometry is available, so output is not marked publication-ready.

No reliable public granted-licence register was verified. `licencias.enabled=false`,
`schedule.enabled=false`, and `geocode.jitter_missing=false`.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_peralada`
  — 2 tests passed, including a non-urbanism employment notice and pagination through
  active and historic pages.
- Live `anuncios_runner.update` capture: 616 rows, complete, not truncated.

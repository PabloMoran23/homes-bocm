# Carballeda de Valdeorras — INE 32017

Live public read completed 2026-12-06. The capture reads the municipal site's
dedicated notice-board page and its linked, paginated municipal post archive.
It does not classify notices by topic. The full notice stream remains pending
classification in the shared pipeline.

## Official sources

- [Municipal notice board](https://concellocarballedavaldeorras.com/?page_id=723) —
  official municipal website page with sections for public employment, plenary
  records, bandos, and tender notices. The sections expose standalone documents
  and accordion entries with attachments.
- [Municipal “Últimas entradas” archive](https://concellocarballedavaldeorras.com/?cat=3) —
  official WordPress archive linked from the board page. It contains municipal
  publication posts and exposes an “Entradas anteriores” link. The adapter
  follows that link through page 13 (`?paged=13`) until no next page remains.
- [Municipal electronic-sede landing page](https://carballeda.ginsainformatica.es/) —
  linked by the municipal website. Its public landing page contains general
  sede information, with no public notice listing or archive exposed there.
  The municipal board page above is the accessible capture source.
- [FEGAMP municipal profile](https://www.fegamp.gal/concello/carballeda-de-valdeorras) —
  identifies the municipal website and sede link. The older
  [e-GINSA address](https://www.e-ginsa.net/32017/) resolves to a login page and
  its certificate is expired; it does not expose a public notice archive.
- Useful separate links: the municipal site's [Perfil do Contratante](https://www.contratosdegalicia.gal/consultaOrganismo.jsp?lang=gl&ID=800&N=371&OR=371)
  is an external procurement service, and the [BOP Ourense](https://www.depourense.gal/boletin-oficial-da-provincia-de-ourense)
  is the general provincial gazette. Neither is included in this municipal-board
  capture; the municipal board's own dedicated tender list is included.

## Capture results and metadata

`municipio.anuncios_runner.update` completed against the live sources with
`status: ok`, 195 distinct notices, 13 archive pages visited, and
`truncated: false` (`complete: true` in `evidence/anuncios_state.json`). The
union contains 65 records from the dedicated board sections and 130 post records
from the archive. Duplicate references to the same WordPress post are collapsed
by canonical post URL; distinct entries remain even where the municipal page
reuses an attachment. The local evidence files are `evidence/anuncios.jsonl`
and `evidence/anuncios_state.json`.

The archive pages returned 10 posts each, 130 total. Their explicit publication
dates run from 2023-07-28 through 2026-12-04. Eleven dated tender accordion
entries also carry explicit publication dates; across the capture, 141 notices
have a documented date. The result retains source titles, publication dates,
original visible categories when supplied, post descriptions, and 216 document
links across 195 notices. The dedicated board includes 49 plenary-record links,
11 tender entries, 4 bandos, and the employment material shown on the page.
Plenary meeting dates embedded in document titles are not converted into
publication dates.

## Coverage and limits

The live board and all 13 exposed archive pages were readable. No pagination
loop, cap, or failed page occurred. A failed archive page in a future capture
keeps previously read records and marks the result truncated. The accessible
sede landing page and legacy login do not expose another public notice list.
The provincial gazette and procurement platform are separate services, not
municipal board mirrors, and are therefore not part of this capture.

The municipal pages publish individual planning-related notices and works, but
research did not verify a reliable planning feed or structured planning archive.
Accordingly `proyectos.enabled` is false; those notices remain in the full
announcement capture. `licencias.enabled`, `schedule.enabled`, and
`geocode.jitter_missing` are false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_carballeda_de_valdeorras` — 5 tests passed.
- Live `municipio.anuncios_runner.update` wrote the capture under the workspace's
  `evidence/` directory and reported 195 rows, 13 archive pages, and a complete
  read.

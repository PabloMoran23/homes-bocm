# Flaçà — research notes

## Notice sources

The municipal homepage links to the AOC e-TAULER at
[https://tauler.seu.cat/inici.do?idens=1706750006](https://tauler.seu.cat/inici.do?idens=1706750006), which redirects to the
public application at [https://tauler.seu-e.cat/inici?idEns=1706750006](https://tauler.seu-e.cat/inici?idEns=1706750006).
The [municipal e-TAULER page](https://flaca.cat/seu-electronica/e-tauler/) and the
[Seu-e “Tauler d'edictes i anuncis” page](https://seu-e.cat/ca/web/flaca/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis)
confirm this is the official notice board. AOC's public API provides the list,
archive, detail, evidence, and document resolution endpoints. Pagination is
zero-based: `page=0` is the newest page; pages `0` through `39` were visited.

The official municipal site also exposes a dedicated [Edictes page](https://flaca.cat/seu-electronica/edictes/)
linking Flaçà-issued BOP PDF notices hosted by Diputació de Girona, and a separate
[Altres edictes page](https://flaca.cat/seu-electronica/altres-edictes/). The
latter links the [POUM amendment notice PDF](https://flaca.cat/media/sites/135/modificacioordenacio_edicte.pdf),
which is not in the e-TAULER response and is included as its own record. The
Edictes page showed nine dedicated municipal BOP entries during research. The
runtime could not fetch either municipal-hosted page (connection refused), so
the adapter attempts both, preserves the independently verified “Altres
edictes” PDF, and marks the combined result truncated when those reads fail.
It does not fetch the general BOP or a separate procurement service.

## Live capture

Captured 2026-12-06 with `municipio.anuncios_runner.update` and
`manifest._output_dir = evidence/`.

- AOC list pages visited: 40 (`page=0` through `page=39`); next page is empty.
- AOC notices captured: 394. AOC's `totalEdictes` value is 394; page counts
  sum to 394 after including the zero-indexed first page.
- Additional municipal “Altres edictes” PDF: 1 record; no publication/retirement
  date or expediente was stated on the source page, so those fields are blank.
- Total JSONL rows: 395 (the 394 AOC records plus the additional edict).
- Explicit AOC publication dates: 394, from 2018-11-05 through 2026-12-01.
- Explicit AOC retirement dates: 353. No date was inferred for the other 41.
- Explicit expediente and source filename from AOC evidence: 394 each.
- AOC descriptions, original classifications, and official document resolver
  links: 394 each. The source classifications include category, subcategory,
  concept, and type. The API does not expose a separate procedure field.
- AOC tags: 385 `HISTORIC`, 9 `ACTIU` at capture time. No category or date
  filter is applied.
- The AOC API confirms all 394 indexed entries, and all 40 list pages returned
  data as expected. Overall `anuncios_state.complete` is false / reader
  `truncated` is true because the two other official municipal archive pages
  could not be fetched in this runtime. Their links and this gap are retained
  here; the e-TAULER records remain available in `evidence/anuncios.jsonl`.

## Planning inventory

The municipal [Urbanisme page](https://flaca.cat/pla-dordenacio-urbanistica/)
links to the Generalitat's official [RPUC query for Flaçà](https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?fromPage=load&municipiSel=17067&reqCode=cerca)
and publishes two named POUM amendments hosted by Diputació de Girona:

- [Modificació puntual del POUM 01/2022](https://www.ddgi.cat/municipis/Fla%C3%A7a/MODIFICACI%C3%93%20PUNTUAL%20POUM%2001-2022.pdf)
- [Modificació puntual del POUM a l'àmbit del PAU-5](https://www.ddgi.cat/municipis/Fla%C3%A7a/MODIF%20PAU5.pdf)

Both PDF links returned HTTP 200 with `application/pdf`; they form the two-record
normal planning inventory in `evidence/proyectos.jsonl`. No dates or geometry
are asserted. The separate “Altres edictes” planning notice remains part of the
notice capture, not the planning inventory. No public register of granted
municipal licences was verified; licences and schedule are disabled.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_flaca`
passes two deterministic tests, including a non-urbanism employment notice
and two-page pagination. The live notice update produced 395 records with
`truncated: true` for the municipal archive-page connection failures described
above.

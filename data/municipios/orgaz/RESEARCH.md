# Orgaz municipal capture research

## Sources and coverage

The official municipal site identifies the Ayuntamiento at [ayto-orgaz.es](https://ayto-orgaz.es/). An official municipal ordinance in the [Boletín Oficial de la Provincia de Toledo](https://bop.diputoledo.es/webEbop/DocGet?anexo=0&bop=140&insert_year=2022&publication_date=25072022#page=12) names `https://sedeorgaz.eadministracion.es/` as the municipal electronic sede. It is configured as the official notice board URL.

The live board request redirected to [the sede's generic error page](https://sedeorgaz.eadministracion.es/Comun/Errores/wfrErrorGeneral.aspx), whose public message says the service is unavailable because the session expired and suggests returning to the start. A public read-only request to the root, without a session, did not expose a notice list or archive. This is a verified access gap, not an empty-board result.

As accessible official alternatives, the adapter unions every item on these municipality-hosted public-information/category lists, without keyword, date, or subject filtering:

- [Información Pública](https://ayto-orgaz.es/informacion-publica.php): 9 linked documents.
- [Licitaciones en curso](https://ayto-orgaz.es/licitaciones-en-curso.php): 9 notices with 17 document links. This is a dedicated municipal listing, included for tender coverage.
- [Adjudicaciones provisionales](https://ayto-orgaz.es/adjudicaciones-provisionales.php): 3 notices with 4 document links.
- [Adjudicaciones definitivas](https://ayto-orgaz.es/adjudicaciones-definitivas.php): page visited; no listed notices.
- [Empleo](https://ayto-orgaz.es/empleo.php): 10 linked notices; each linked article was visited.
- [Becas para la realización de Prácticas](https://ayto-orgaz.es/becas.php): 10 linked notices; each linked article was visited.
- [Ayudas y Subvenciones](https://ayto-orgaz.es/ayudas.php): 9 linked notices; each linked article was visited.

The 7 category/list pages exposed no next-page control during the capture. The parser follows explicit pagination links when present; its pagination behavior is covered by a deterministic two-page test. The generic municipal news archive and the historical legislation catalogue were reviewed as separate site sections, not represented as notice-board/gazette feeds. The general BOP Toledo and independent procurement services are not imported as municipal feeds; no dedicated Orgaz issue archive on either was found.

## Live capture

Capture date: 2026-12-06. `municipio.anuncios_runner.update` wrote 50 deduplicated notices to `evidence/anuncios.jsonl`; `evidence/anuncios_state.json` records `complete: false` because the official board was inaccessible. All 50 records have stable unique IDs and absolute source URLs. Categories and counts from the municipality's own list headings are: empleo 10, becas 10, información pública 9, licitaciones 9, ayudas y subvenciones 9, adjudicaciones provisionales 3, adjudicaciones definitivas 0. 29 detail pages explicitly showed publication dates, which are stored as ISO dates; the other 21 records had no publication date visible in the captured source page. There are 36 attachment links on 25 records. The source pages did not expose expediente/procedure fields for these entries.

Visited 37 pages total: the official sede root (redirected to its generic error page), 7 municipal list pages, and 29 linked employment/scholarship/aid article pages. The capture reported 36 additional page requests in the reader result. Raw HTML for the board response, all 7 list pages, and all 29 article pages is preserved in `evidence/source-*.html`; `evidence/source_pages.json` records requested/final URLs, response status, content type, and byte counts. The JSONL and state file are also preserved there.

## Planning and other manifest settings

The municipal site has old planning-related documents but no reliable current municipal planning feed or exposed active planning inventory. The manifest therefore sets `proyectos.enabled: false` and explains this coverage limit. `licencias.enabled` and `schedule.enabled` are false, and `geocode.jitter_missing` is false. No coordinates or dates have been inferred.

## Validation and status

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_orgaz` passes 3 tests, covering a non-urbanism employment notice, stable pagination across two pages, and documented Spanish date conversion. Because the verified official board request still redirects to the session-expired error page, this municipality's notice coverage is **blocked/partial** until the sede board or its archive is publicly readable. The 50 municipal-site notices are usable partial capture; they do not prove completeness of the official board.

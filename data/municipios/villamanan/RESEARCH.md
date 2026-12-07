# Villamañán (INE 24212)

Research and live public capture performed 2026-12-06. The capture uses only
anonymous, read-only public HTTP access. New notice records remain pending
classification for the shared pipeline.

## Official notices

- [Current electronic notice board](https://villamanan.sedelectronica.es/board/) —
  official Gestiona board, captured through the shared `read_board` reader. The
  live session returned 10 notices and one “Mostrar más” AJAX page; the reader
  completed without a cap or loop. The live snapshot includes employment,
  election, subsidy, property, local-calendar and general-procedure notices,
  without subject filtering. Every row had an explicit publication date and the
  source category and procedure fields (10 each). Dates span 2026-03-06 through
  2026-11-30. Source document links are the board's `preview-document` URLs.
- [Municipal website notice-board index](https://www.aytovillamanan.es/ayuntamiento/tablon-de-anuncios/) —
  links to both the e-sede board and [the former municipal web-board archive](https://www.aytovillamanan.es/ayuntamiento/tablon-de-anuncios/indexOld.html).
  The archive is a single public index with 10 linked records dated 2016-08-03
  through 2020-06-19. Its records include a services tender, an employment-plan
  subsidy, a municipal committee notice and BOP/BOCyL notices; the archive
  record URLs and displayed dates are preserved. No additional archive pages
  or pagination controls were exposed on that index.
- [Public employment list](https://www.aytovillamanan.es/ayuntamiento/Empleo/) —
  a separate official employment page with one currently exposed selection
  notice and a linked bases PDF. It has no publication date on the page, so the
  capture leaves the date empty. This page is included in the union even though
  the old tablon archive is not the only employment source.

The live local `anuncios_runner.update` capture wrote 21 deduplicated notices:
10 current e-sede, 10 archive and 1 employment-page record. Twenty have an
explicit publication date; one has none. E-sede records retain their original
category, procedure, description, expediente and document URL where supplied.
The result was `status=ok`, `clicks=1`, `truncated=false`, with
`anuncios_state.complete=true`. The source did not expose a separate historic
archive within the active Gestiona board. The municipal website's linked old
archive was captured as an additional source. The general BOP de León and the
independent procurement platform are not municipal-dedicated mirrors and are
outside this capture; the municipal site links to those services separately.

## Planning feed

- [Municipal urban-planning page](https://www.aytovillamanan.es/ayuntamiento/normativa-municipal/urbanismo/) links to the Junta de Castilla y León's municipality-specific [PLAU current and historic-document listing](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=24&municipio=212&bIncluirHist=S) and [PLAI information-publication listing](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlai.do?bInfoPublica=S&provincia=24&municipio=212).
- The live PLAU listing confirms municipality INE `24212` and exposes nine planning records, including historical records. The adapter includes the “Mostrar históricos” option, preserves the catalogued title, instrument, stable document ID and official index/files links. Seven entries have a distinct explicit publication date; all nine have an explicit agreement date. No coordinates or geometry are provided by this catalog, so records are document inventory only and `publication_ready` is false.
- The PLAI page loaded successfully and confirmed the same municipality, but its document listing is empty. The feed did not report an access failure.

## Other pages and coverage

The municipal homepage, [map/site index](https://www.aytovillamanan.es/mapa-web/),
[contractor profile](https://www.aytovillamanan.es/perfil-del-contratante/) and
the linked municipal planning page were checked to find dedicated lists. The
contractor profile links to a historical profile and external/current
procurement services; these are not municipal notice-board mirrors. The
planning page's PLAU/PLAI feeds are captured as planning inventory rather than
announcement-board notices. No dedicated municipal gazette or provincial-hosted
mirror/issue archive was found. The municipal `Normativa urbanística` page
contains the PLAU/PLAI links above; it has no additional document list itself.

## Validation and local evidence

- `python -m unittest municipio.test_villamanan`: 4 tests passed, including a
  non-urbanism employment notice and two-page Gestiona pagination.
- Live notice capture: `evidence/anuncios.jsonl` and
  `evidence/anuncios_state.json` (21 rows, complete).
- Live planning inventory: `evidence/proyectos.jsonl` (9 rows).
- No external writes, deployments, GitHub actions or database writes were made.

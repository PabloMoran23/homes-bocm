# Castrelo de Miño: municipal source research

## Notice capture

Primary source: the municipal notice board on the council's official electronic
office: <https://castrelo.sedelectronica.gal/board/>. The council's official
website links to this sede, and the sede's public navigation links to `/board/`.
The route shows **Todos** (all categories). The UUID route linked from the
municipal employment page is category-filtered, so it is not used as the capture
URL. The all-category list includes notices regardless of subject and exposes
the original document name, case number, procedure, category, description and
publication date. Document preview pages expose their source PDF.

No separate public archive or next-page control appeared in the all-category
list on the capture date. Its search form is present, but no archive route or
historic-list control is offered. The official `/info.0` landing page returned
a redirect loop to this read-only client; the dedicated `/board/` route worked
and exposed the full public list. The captured table contained two notices.

Live capture with `municipio.anuncios_runner.update` on 2026-12-06:

| Board rows | Pagination pages | State | Publication dates | Available source metadata |
| ---: | ---: | --- | --- | --- |
| 2 | 1 (0 pagination clicks) | complete | 2026-11-10; 2025-01-02 | title, case, procedure, category, description, preview URL and PDF |

Both notices retain their source category (`Anuncios`) and procedure:

- `022-CASTRELO DE MIÑO`, case `127/2026`, procedure `Padrón Municipal de Habitantes`, description `CENSO DE ELECTORES MES DE NOVEMBRO`, published 2026-11-10.
- `Lista definitiva de canditatos a xurado`, case `15/2025`, procedure `Certificados ou Informes`, description `EXPOSICIÓN DA LISTA DEFINITIVA DE CANDIDATOS A XURADO`, published 2025-01-02.

Neither row exposes an end date. The adapter leaves it empty. Both records have
stable IDs derived from the official document UUID. Each published PDF URL was
reachable using the anonymous session established by the public board; PDFs
and preview HTML are retained in the job evidence directory.

The sede also links to the independent Galicia procurement profile at
<https://www.contratosdegalicia.gal/portada.jsp>. That is a separate procurement
service, not a municipal notice-board mirror. The general Ourense provincial
gazette is likewise separate. Neither feed is merged into this municipal-board
capture; notices the council places on its own board remain included.

## Planning feed

The council's official urbanism page identifies its municipal planning
responsibilities and links “Normas subsidiarias de Castrelo de Miño” to the
Xunta's SIOTUGA municipal inventory:
<https://www.castrelo.gal/gl/servizos/tipo/urbanismo/servizo/urbanismo.htm>.
The current inventory endpoint is
<https://siotuga.xunta.gal/siotuga/inventario.php?token=2cb473e669c39c41b32f41c8c121ba85&lang=es_ES&idconcello=32022>.
The adapter reads the official inventory's general-plan, development-plan,
historic-plan and rural-settlement-boundary lists (SIOTUGA classes 14, 13, 16
and 18), then deduplicates by SIOTUGA document ID.

Live inventory results on 2026-12-06:

- General planning (class 14): 4 records.
- Development planning (class 13): 2 records.
- Historic planning (class 16): 1 record.
- Rural-settlement boundaries (class 18): no records (`null` response).
- Total distinct municipal planning records: 7.

Available dates are preserved as supplied by SIOTUGA: approval (`fechaaddef`),
BOP publication (`fechabop`) and DOG publication (`fechadog`). The PGOM record
reports approval 2022-01-27, BOP publication 2022-07-09 and DOG publication
2022-02-14. The other dated records range from 1985-07-30 through 2001-11-29
for approval, with the exact dates retained on each row in `proyectos.jsonl`.
The planning service does not provide verified project geometry or coordinates;
these remain empty. This is a verified planning feed, so `proyectos.enabled`
remains true.

## Evidence and limits

The evidence directory contains the captured `anuncios.jsonl` and state, raw
municipal board and urbanism HTML, both notice preview pages and PDFs, the raw
SIOTUGA inventory page and each of the four JSON list responses, plus the
resulting seven-row planning capture. The board read was complete at the
exposed all-category listing and showed no pagination. This capture does not
claim to include the unrelated provincial gazette or independent procurement
service.

No reliable public register of granted licences was found; `licencias.enabled`
is false. No municipal publication schedule was exposed; `schedule.enabled` is
false. Missing geometries are not jittered.

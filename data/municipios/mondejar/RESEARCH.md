# Mondéjar municipal source research

## Official sources and scope

- **Municipal electronic notice board:** [https://mondejar.sedelectronica.es/board/](https://mondejar.sedelectronica.es/board/). The municipal website at [https://mondejar.eu/](https://mondejar.eu/) links to this sede; the sede home page redirects to `/info` and links to the full board. The home page only highlights a subset, so the adapter uses `/board/` and the shared Gestiona reader.
- **Planning inventory:** [https://mondejar.sedelectronica.es/transparency/e3eac57b-6c2d-4f39-a25b-358a8011b9cd/](https://mondejar.sedelectronica.es/transparency/e3eac57b-6c2d-4f39-a25b-358a8011b9cd/), the municipal transparency section “7.2. Normativa urbanística”. Its four public document categories expose ordinances (9), plan sheets (17), sector and unit fiches (2), and protected assets (1). The adapter follows the public Wicket category actions and the “Mostrar más” pagination to collect all 29 document links. These are source document links, not dated publication notices; the pages provide no publication dates or geometry.
- The general [Boletín Oficial de la Provincia de Guadalajara](https://boletin.dguadalajara.es/boletin/) and the separate [Perfil de contratante](https://contrataciondelestado.es/wps/poc?uri=deeplink%3AperfilContratante&ubicacionOrganica=HTt%2BvOGfEeI%3D) are useful related sources, but are not dedicated municipal notice boards or municipal issue archives. They are outside this capture. No separate municipal archive control was exposed in the board or sede navigation during this review.

## Live notice capture

Ran `municipio.anuncios_runner.update` with the loaded Mondéjar manifest and `_output_dir` set to the workspace `evidence/` directory. The shared Gestiona reader returned `status=ok`, **12 notices**, one “Más publicaciones” click, and `truncated=false` (`complete=true`). It visited the board page and one AJAX continuation page. Evidence is preserved in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

Dates explicitly available in the board span **2025-12-18 through 2026-12-04**. The notice rows preserve their official document preview URL, title, publication date, expediente, procedure, category, and description where supplied. Attachment copies are exposed through a “Descargar una copia” action on the official preview-document page; the shared reader retains each public preview-document URL. No separate attachment URL is present in the board row.

Captured titles and source metadata, newest first:

| Publication date | Original category | Original procedure | File / title |
|---|---|---|---|
| 2026-12-04 | Anuncios | Contrataciones Patrimoniales | 456/2026 — ANUNCIO DE ACTO PÚBLICO DE APERTURA DE PROPOSICIONES |
| 2026-11-13 | Anuncios | Licencias Urbanísticas | 482/2026 — Anuncio DOCM calificación urbanística Fco de Lucas e Hijos, S.A. |
| 2026-11-09 | Anuncios | Disposiciones Normativas | 716/2026 — 20261103 Certificado pleno punto 6. Expte 716-2026 |
| 2026-11-09 | Anuncios | Disposiciones Normativas | 716/2026 — 20261105 Anuncio provisional 716-2026 |
| 2026-11-03 | Órganos de gobierno | Convocatoria de El Pleno | PLN/2026/6 — ACTA DEL PLENO 2026-0006 |
| 2026-10-01 | Órganos de gobierno | Convocatoria de El Pleno | PLN/2026/5 — ACTA DEL PLENO 2026-0005 |
| 2026-09-03 | Órganos de gobierno | Convocatoria de El Pleno | PLN/2026/4 — ACTA DEL PLENO 2026-0004 |
| 2026-06-25 | Órganos de gobierno | Convocatoria de El Pleno | PLN/2026/3 — ACTA DEL PLENO 2026-0003 |
| 2026-04-29 | Órganos de gobierno | Convocatoria de El Pleno | PLN/2026/2 — ACTA DEL PLENO 2026-0002 |
| 2026-03-26 | Órganos de gobierno | Convocatoria de El Pleno | PLN/2026/1 — ACTA DEL PLENO 2026-0001 |
| 2026-03-06 | Órganos de gobierno | Convocatoria de El Pleno | PLN/2025/11 — ACTA DEL PLENO 2025-0011 |
| 2025-12-18 | Órganos de gobierno | Convocatoria de El Pleno | PLN/2025/10 — ACTA DEL PLENO 2025-0010 |

The two `Anuncios` published on 2026-11-09 include descriptions about the municipal micro-enterprise nursery regulation and its provisional announcement; the 2026-11-13 row describes an application for an aviculture expansion. The board also includes a non-urbanism public-procurement opening notice and eight plenary-act notices. No subject or date filters are applied by the capture.

## Coverage limits and configuration

- This live read establishes complete coverage of the rows currently exposed by the official active board; it does not establish a separate historic archive beyond those rows. No archive link was found in the board UI or public navigation.
- The official planning transparency tree is a current-document inventory. The adapter returns 29 documents with source titles, categories and official preview links; it does not infer dates, geometry, or project phases.
- No reliable public register of granted licences or public meeting schedule was verified. `licencias.enabled` and `schedule.enabled` are false; `geocode.jitter_missing` is false.
- New notice rows are configured as pending classification. Original categories and procedures are retained for downstream research.

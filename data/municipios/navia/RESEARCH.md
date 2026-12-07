# Navia — INE 33041

## Official notice sources

- [Municipal electronic sede](https://navia.sede.e-ayuntamiento.es/) — the
  municipality links here from its official website. The sede navigation has
  separate entries for “Tablón de anuncios y edictos” and “Perfil del
  Contratante”.
- [Tablón de anuncios del Ayuntamiento](https://navia.sede.e-ayuntamiento.es/informacionpublica/infopublica.action)
  — the dedicated municipal listing. The municipality's [administration
  page](https://www.ayto-navia.es/es/web/cast/a2-administracion-electronica)
  and [documents submitted for public
  information](https://www.ayto-navia.es/es/documentos-sometidos-a-informacion-publica)
  identify the sede tablon as the location for announcements.
- The listing groups records by their original board category and exposes a
  public search form with a “Todos” action. The reader submits this all-records
  view and follows each public detail page. Each detail page exposes the
  publication dates and downloadable file links.

The separate “Tablón de edictos de otras administraciones” is explicitly for
other authorities, so it is not part of this municipal capture. The separate
Perfil del Contratante is the procurement service rather than the municipal
notice board. The general BOPA is a provincial gazette; BOPA references and
documents linked from municipal notices are preserved as attachments, but the
general gazette is not treated as a Navia feed. No dedicated municipal mirror
or separate public archive outside the sede board was found. The “Todos” view
returned the same 89 entries as the board listing during verification.

## Live capture and coverage

Live read on 2026-12-07 through `municipio.anuncios_runner.update`, with the
manifest output directory set to the requested `evidence/` folder. The capture
visited 1 public listing page, submitted the “Todos” archive view once, and
visited 89 individual detail pages (91 successful HTTP responses total). It
returned 89 unique notices across all 10 categories with `truncated: false`.
The two additional listed categories, “Bandos de alcaldía” and “Ordenanzas y
reglamento”, were explicitly shown by the board as having no publications.

| Original board category | Notices |
| --- | ---: |
| Anuncios Varios | 6 |
| Convocatoria Organos de Gobierno | 1 |
| Licitaciones y anuncios de contratación | 35 |
| Notificaciones: Multas y otros | 20 |
| Oferta de empleo público y selección de personal | 11 |
| Padrón municipal de habitantes | 4 |
| Patrimonio Municipal | 1 |
| Servicios económicos | 3 |
| Subvenciones, premios, ayudas y becas | 6 |
| Urbanismo | 2 |

All 89 records had an explicitly published date (2023-06-28 through
2026-12-04). The source also supplied a bulletin date on 25 records
(2023-07-07 through 2026-11-30), and an expected end date on 21 records
(2026-12-09 through 2027-06-18). The detail pages exposed 506 file links across
all 89 records; file descriptions are retained. The capture found an
expediente identifier in 19 titles. The board does not expose a separate
procedure field on these detail pages. No dates are synthesized from crawl or
server timestamps. Stable IDs use the municipal sede's publication ID, and
session IDs are removed from public URLs.

The capture artifacts are [anuncios.jsonl](../../../evidence/anuncios.jsonl)
and [anuncios_state.json](../../../evidence/anuncios_state.json). New rows
are pending classification in the shared pipeline. No subject or date filters
were applied.

## Planning and other feeds

The board contains two notices in the “Urbanismo” group; those remain in the
announcement capture. The municipal website's planning and transparency
material did not provide a reliable structured feed of individual planning
projects, so `proyectos.enabled` is false. No public register of granted
licences was verified (`licencias.enabled: false`). Scheduled ingestion is
disabled and missing coordinates are not jittered.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_navia` — 2 tests passed, including a non-urbanism employment notice and multi-page listing traversal.
- Live `anuncios_runner.update`: `status: ok`, 89 rows, 1 “Todos” request, `truncated: false`.

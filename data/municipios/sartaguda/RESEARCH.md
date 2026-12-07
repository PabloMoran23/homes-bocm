# Sartaguda municipal sources

Research and live capture: 2026-12-06. Capture output and source HTML are in the job evidence directory: `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, `evidence/sartaguda-board.html`, and `evidence/sartaguda-avisos-municipales.html`.

## Official notice feeds

1. [Sede Electrónica de Sartaguda: tablón de anuncios](https://sartaguda.sedelectronica.es/board/). The official e-sede identifies itself as Sartaguda's electronic seat and its page title is “Tablón de anuncios”. The shared Gestiona reader found one current row and no “Mostrar más” pager. It was captured with the source document preview URL and all exposed fields: title “Bases subvención actividades SEP2026-AGO2027”, expediente `589/2026`, procedure “Concesión de Subvenciones”, category “Anuncios”, description “Subvención actividades”, and publication date `2026-11-17`. No end date was shown. It was assigned a globally unique `gestiona-` hash ID.
2. [Avisos Municipales](https://sartaguda.net/avisos-municipales/). The municipality's own site labels this an archive of municipal notices and describes cards as information from Ayuntamiento de Sartaguda. The complete exposed listing returned 391 notice cards in one HTML response; there was no next-page control. The adapter follows pagination when exposed, deduplicates by canonical article URL, and captures title, article URL, source URL and available excerpt. The listing exposed no publication dates, category or procedure for these cards, so those fields were left absent. IDs use a stable hash of each article URL. This feed includes non-urbanism material (employment announcements, tax rolls, municipal notices and other subjects); no topic filtering is applied.

## Live result and coverage

The requested `municipio.anuncios_runner.update` run wrote 392 records to `evidence/anuncios.jsonl`: 1 Gestiona board notice and 391 municipal archive notices. The state reports `complete: true`, `truncated: false`, `clicks: 0`. Visited list pages: the e-sede board once and the municipal archive once. The archive's 391 individual article URLs are retained in the output; article detail pages were not needed to capture the listing metadata. Dates in the records: one explicit publication date (`2026-11-17`); the other 391 have no date supplied by their listing page. The board notice retained the published category and procedure. New records remain pending classification.

No partial listing, loop, cap, or failed page was observed. This completeness statement covers the two verified municipal feeds above and the content they expose publicly; it does not claim that every historical article detail page was traversed. The e-sede board only exposed current notices and did not offer a public archive control in the captured page.

## Other sources and scope

The [Boletín Oficial de Navarra](https://bon.navarra.es/) is a general provincial gazette, not a dedicated Sartaguda municipal issue archive, so it is outside this municipal capture. Navarra's procurement portal is a separate procurement service rather than Sartaguda's dedicated notice board; procurement advertisements posted on the municipal board/archive are captured, but no unrelated procurement feed was added. These links can help locate legal publications without treating their exclusion as a gap in the municipal board.

No reliable public municipal planning feed was verified, so `proyectos.enabled` is false. Planning-related notices that appear in either notice feed remain included in the announcement capture. Licences and schedule are disabled; missing-coordinate jitter is false.

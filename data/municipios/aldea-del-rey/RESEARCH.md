# Aldea del Rey: notice capture research

## Official sources

- The municipal portal links its “E-Tablón de Edictos” to the dedicated
  Diputación de Ciudad Real mirror: [Aldea del Rey on Sedes Electrónicas de
  Ciudad Real](https://sedescr.dipucr.es/aldea-del-rey/). That page identifies
  the municipality and exposes recent notices, a paged list, and “MOSTRAR
  TODO”. The adapter follows the expansion, which returned six notices in the
  capture.
- The mirror links to the operative municipal board:
  [Diputación e-tablón, entity 055](https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=055).
  Its “Últimas publicaciones” list and “Ver Histórico” archive are separate
  views. The adapter reads the latest list, switches to the public historical
  view, and follows every page exposed by the RichFaces paginator. At capture,
  the archive had three pages of ten notices each. Document links point to the
  official repository under
  [the municipal mirror’s document archive](https://sedescr.dipucr.es/contenido/general/etablon/repositorio/055/).
- The municipal portal also publishes public items in its full
  [Anuncios archive](https://www.aldeadelrey.es/category/anuncios/) and
  [Avisos Generales archive](https://www.aldeadelrey.es/category/avisos-generales/).
  The adapter follows each category’s pagination and reads every unique post
  linked from those lists, including its body and attachment links where
  available. These lists are captured without subject or date filters.
- The [BOP de Ciudad Real search](https://bop.dipucr.es/buscador) is a useful
  separate provincial gazette. It is not included: it is the general provincial
  gazette, not a dedicated Aldea del Rey municipal board or issue archive.
  Independent procurement services are likewise outside this municipal-board
  capture.

## Live capture

The requested `municipio.anuncios_runner.update` run used the manifest with
`_output_dir` set to `evidence/`. It completed on 2026-12-06 with status `ok`,
40 rows, `truncated: false`, and `complete: true` in `evidence/anuncios_state.json`.
The resulting `evidence/anuncios.jsonl` contains the deduplicated union below.

| Feed | Pages visited | Source rows before cross-feed deduplication |
| --- | ---: | ---: |
| Current e-tablón list plus its three historical pages | 4 | 30 |
| Diputación municipal mirror landing and “MOSTRAR TODO” AJAX response | 2 | 6 |
| Municipal Anuncios and Avisos Generales pages plus ten unique post pages | 12 | 10 |
| **Total requests/pages** | **18** | **40 final notices** |

The mirror’s six notices overlap the e-tablón records and are merged by exact
title, preserving both source URLs. Items appearing in both municipal categories
are collapsed by their stable municipal post ID. The final rows retain globally
stable IDs, title, source URLs, attachment URLs, and original e-tablón category
and service/procedure when exposed. New captures remain pending classification.

Thirty of the 40 final notices have an explicit publication date, from
2026-02-05 through 2026-12-01; e-tablón end dates are retained when present.
The other ten municipal web posts expose no publication date in the captured
archive or post content, so their date fields are empty. The capture has 26
distinct non-empty original category values and 33 records with a document or
attachment link. No date or location is inferred.

No page loop, page cap, or failed source occurred. The mirror uses a TLS
certificate that the local Python trust store does not validate; it was read
over HTTPS with certificate validation disabled for that host. Its response
was available and yielded the same six notices as the e-tablón. No general BOP
or separate procurement feed is needed to complete the municipal board.

## Planning and other manifest coverage

No dedicated, reliable municipal planning inventory was found among the
reviewed sources. The e-tablón and municipal notice categories may publish
planning matters, and those records remain in the all-subject notice capture;
there is no separate verified planning feed to populate the normal project
output. Therefore `proyectos.enabled` is `false`. `licencias.enabled` and
`schedule.enabled` are `false`, and `geocode.jitter_missing` is `false`.

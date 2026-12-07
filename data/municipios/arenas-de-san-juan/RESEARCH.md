# Arenas de San Juan: notice capture research

## Official sources

- Municipal Gestiona notice board: <https://arenasdesanjuan.sedelectronica.es/board/>. The municipal seat creation notice published in the Diputación archive identifies this as the Ayuntamiento's official seat: <https://sedescr.dipucr.es/contenido/general/etablon/repositorio/058/33310.pdf>.
- Dedicated municipal eTablon hosted by Diputación de Ciudad Real: <https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=058>. The Ayuntamiento-specific directory links directly to this board: <https://sedescr.dipucr.es/arenas-de-san-juan/>. Its default page exposes “Últimas publicaciones” and “Ver Histórico”; the history is paginated.
- Official municipal Infomancha pages linked from the Diputación directory: [Anuncios y Licitaciones](https://arenasdesanjuan.infomancha.com/seccion-59/anuncios-y-licitaciones/), [Convocatorias de Empleo](https://arenasdesanjuan.infomancha.com/seccion-199/convocatorias-de-empleo/), and [Ordenanzas](https://arenasdesanjuan.infomancha.com/seccion-47/ordenanzas/). These lists expose document attachments directly.
- Useful separate pages: [Perfil del Contratante](https://arenasdesanjuan.infomancha.com/seccion-165/perfil-del-contratante/) is a separate procurement service; [Plenos Municipales](https://arenasdesanjuan.infomancha.com/seccion-35/plenos-municipales/) is an archive of meeting minutes, not an announcement board. Neither is included in the notice feed. The general BOP is also outside this municipal capture; municipal notices mirrored on eTablon are included.

## Capture and coverage

The live capture was run with `municipio.anuncios_runner.update` on 2026-12-07, with `manifest._output_dir` set to `evidence/`. It wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

| Source | Pages read | Records before union | Notes |
| --- | ---: | ---: | --- |
| Municipal Gestiona board | 1 | 7 | Shared `gestiona_board.read_board`; no “Mostrar más” pagination link was present. Includes employment, tender, environmental, election, and electronic-administration notices. |
| Diputación eTablon recent list and history | 1 recent list + 6 history pages | 57 | 2 current/recent entries plus 55 historical notices; five page advances. The archive exposes titles, descriptions, service, original category, publication date, end date, and PDF attachment IDs/links. |
| Infomancha Anuncios y Licitaciones | 1 | 13 | All PDF links exposed on the page. |
| Infomancha Convocatorias de Empleo | 1 | 32 | All PDF links exposed on the page. |
| Infomancha Ordenanzas | 1 | 1 | All PDF links exposed on the page. |

One document URL appears in both Infomancha Anuncios y Licitaciones and Convocatorias de Empleo and is deduplicated by its canonical URL. The final union has 109 notices: 7 Gestiona, 57 eTablon, and 45 Infomancha. The runner reports `status: ok`, `clicks: 8`, `truncated: false`, `complete: true`, and 109 rows. The eight clicks are five eTablon page advances plus three Infomancha page requests; the first page reads are not counted as clicks by the runner.

Dates are explicit in the two board feeds for 64 records, spanning 2024-12-23 through 2026-12-01; 57 eTablon records also provide an explicit end date. The three Infomancha lists do not show publication or expiry dates, so their 45 records retain empty date fields. The lists show titles, file URLs, and section/category labels; they do not expose expediente numbers or a separate procedure field. Direct Gestiona records include the fields actually shown in its board, including expediente, procedure, category, description, publication date, and preview-document URL where available. Captures remain pending classification.

All identified source pages responded successfully during capture, and every exposed eTablon history page and Infomancha section page was read. The Infomancha section pages have no next-page control; capture covers the complete documents exposed on those pages, not records the site does not publish there. No reliable municipal planning/project feed was found; urbanism notices that are actually published in the captured notice sources remain included. Accordingly `proyectos.enabled` is false, with coverage explained in the manifest. No separate procurement feed or general provincial BOP feed is used.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_arenas_de_san_juan` passes five deterministic tests. They cover a non-urbanism employment notice, two-page Gestiona pagination and union, archive metadata and distinct same-title documents, and Infomancha attachment parsing without inferred dates.

# Zeanuri — INE 48024

Research and live capture: 6 December 2026.

## Official notices

The municipal site identifies its public board at
[Últimos anuncios](https://www.zeanuri.eus/es-ES/Ayuntamiento/tablonanuncios/ayuntamiento/Paginas/ultimos-anuncios.aspx).
The former `egoitza.zeanuri.eus` host redirects to the same official site. The
board is a SharePoint-backed municipal notice service, not a Gestiona board.

The adapter reads the combined recent-notices page and each municipal section:
[Personal](https://www.zeanuri.eus/es-ES/Ayuntamiento/tablonanuncios/ayuntamiento/Paginas/Personal.aspx),
[Padrón](https://www.zeanuri.eus/es-ES/Ayuntamiento/tablonanuncios/ayuntamiento/Paginas/Padron.aspx),
[Otros](https://www.zeanuri.eus/es-ES/Ayuntamiento/tablonanuncios/ayuntamiento/Paginas/Otros.aspx),
[Órganos](https://www.zeanuri.eus/es-ES/Ayuntamiento/tablonanuncios/ayuntamiento/Paginas/Organos.aspx),
[Ordenanzas](https://www.zeanuri.eus/es-ES/Ayuntamiento/tablonanuncios/ayuntamiento/Paginas/Ordenanzas.aspx),
[Actividades](https://www.zeanuri.eus/es-ES/Ayuntamiento/tablonanuncios/ayuntamiento/Paginas/Actividades.aspx),
and [Presupuestos](https://www.zeanuri.eus/es-ES/Ayuntamiento/tablonanuncios/ayuntamiento/Paginas/Presupuestos.aspx).
The public [third-party notices section](https://www.zeanuri.eus/es-ES/Ayuntamiento/tablonanuncios/ayuntamiento/Paginas/Otras.aspx)
is also read, including because it is an exposed official board category.
The board sitemap at [sitemap.xml](https://www.zeanuri.eus/sitemap.xml) exposes
older individual notice pages; the adapter unions these with the current lists
and deduplicates by canonical detail-page URL. The board also exposes an
“Anuncios de otras administraciones públicas y de terceros” category. Its
seven pages found in this capture remain included because they are published
in the municipal board; their original category is preserved.

The municipal site publishes attached notice PDFs under
`https://www.zeanuri.eus/TablonDocumentos/` and publication attestations under
`https://www.zeanuri.eus/TablonFirmas/`. Each record retains its canonical
official notice URL, original title/category, sender, available validity dates,
and direct attachment URLs. The detail pages label a validity period rather
than a publication date, so the dates are stored as `fecha_inicio_vigencia`
and `fecha_fin_vigencia`; `fecha_publicacion` remains empty. No expediente,
procedure, or substantive description field was present in the parsed detail
pages. Attachment labels and the original source pages are preserved as
evidence links.

## Live capture and coverage

`municipio.anuncios_runner.update` ran with `manifest._output_dir` set to the
workspace `evidence/` directory. It wrote `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json`.

- 67 municipal pages visited: 9 current list pages and 58 unique notice detail
  pages. All 66 returned successfully in the instrumented run.
- 58 notices captured, all with class `pendiente`; 116 direct attachments were
  retained.
- All 58 rows document both validity dates. The observed start dates range from
  `2023-06-28` to `2026-11-24`. None of the detail pages explicitly labels a
  publication date.
- Original categories: Órganos colegiados 21; Padrón municipal 8; Ordenanzas
  generales, reglamentos y planes urbanísticos 8; Presupuestos y ordenanzas
  fiscales 7; Anuncios de otras administraciones públicas y de terceros 7;
  Otros anuncios 4; Actividades municipales 2; Área de personal 1.
- The main and mobile sitemaps currently expose 500 URLs each and are
  duplicates. Since the sitemap page is at the 500-URL limit and offers no
  continuation link, older archived notice pages beyond its exposed entries
  may be missing. The capture correctly reports `truncated: true` and
  `complete: false`; no individual list/detail request failed. The live result
  is therefore useful but does not claim complete archive coverage.

The general [Boletín Oficial de Bizkaia](https://www.bizkaia.eus/es/boletin-oficial-de-bizkaia)
and the separate [Euskadi procurement profile](https://egoitza.zeanuri.eus/kontratazioa/)
are useful official sources for other publication types. The general provincial
gazette and separate procurement service are outside this municipal-board
capture; they are not treated as missing board categories.

## Planning, licences and scheduling

Open Data Bizkaia publishes [Planeamiento urbanístico — Zeanuri](https://opendata.euskadi.eus/catalogo/-/planeamiento-urbanistico-zeanuri/),
including global planning statistics and a rural-nuclei inventory. The dataset
describes the global figures as indicative and says binding plan documents are
held in the responsible administrations' archives. It is not a feed of
individual planning projects or their processing, so `proyectos.enabled` is
false. It provides no verified public grant-of-licence register; licences and
scheduling are disabled. No coordinates are inferred, and
`geocode.jitter_missing` is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_zeanuri -v`: 3 tests passed, including a non-urbanism notice and multi-page pagination/deduplication.
- Live runner result: 58 rows, 67 pages, `truncated: true` because the official sitemap is at its URL cap.

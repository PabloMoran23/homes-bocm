# Valdetorres — INE 06138

Verified live on 2026-12-06. The capture includes every record exposed by the
official municipal announcement lists checked below. All emitted records are
left `pendiente` for later classification; no subject filters are applied.

## Official notice sources

- [Gestiona electronic board](https://valdetorres.sedelectronica.es/board/) —
  21 current announcements. The shared `municipio.gestiona_board.read_board`
  reader visited the initial page and made two “Mostrar más” AJAX requests;
  it reached the end without truncation. It exposed title, expediente,
  procedure, original category, description, publication date and preview
  document URL. Dates: 2026-11-16 through 2026-12-03.
- [Municipal Tablón archive](https://valdetorres.es/plantilla.php?enlace=tablondeanuncios)
  — 143 document entries, with title, explicit “Fecha de Alta”, description
  and municipal attachment URL. Dates displayed: 2006-01-01 through
  2026-03-24. One entry displays 01/01/2006 despite a newer-looking filename;
  the capture preserves the date exactly as published and does not infer a
  replacement.
- [Older municipal Tablón index](https://valdetorres.es/tablon.php) — one
  announcement, “BANDOS, ANUNCIOS Y RESOLUCIONES DE ALCALDÍA”, dated
  2023-06-02, linking to its [public detail/archive](https://valdetorres.es/ver.php?pag=121).
  That detail exposes 350 dated records (144 documents and 206 image notices),
  dated 2024-09-12 through 2026-04-21, with descriptions and attachment URLs.
  Dated items matching the current archive were deduplicated across sources;
  distinct same-title items on one source remain separate.
- [Municipal Tablón Atom feed](https://valdetorres.es/atomtablon.php) — one
  entry mirroring the older index item. Its `updated` timestamp is
  2023-06-21; the feed has no `published` timestamp, so that update value is
  not used as a publication date.
- [Municipal employment page](https://valdetorres.es/plantilla.php?enlace=ofertalaboral)
  — the “OFERTA LABORAL” section is accessible and currently has no listed
  notices. The reader validates the page heading and accepts this as a verified
  empty list.
- [Valdetorres BOP list](https://valdetorres.es/bop.php) — the municipality’s
  dedicated list of 11 BOP announcements, linked from the municipal homepage.
  All 11 linked [official BOP article pages](https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=165113&FechaSolicitada=202611060000)
  were read. Article pages provide full published text, title, issue/date,
  article number, and the source section “Administración Local / Ayuntamientos”
  with Ayuntamiento de Valdetorres. Dates in the list run from 2026-02-20 to
  2026-11-06. No attachment links were exposed on the article pages. The list
  has no older-page controls; no broader BOP search or general provincial issue
  archive was included.

The municipal homepage also links the separate [state procurement profile](https://contrataciondelestado.es/wps/portal/plataforma/inicio).
That independent procurement service is outside this municipal notice capture;
the Valdetorres notice board itself includes any procurement notices it posts.

## Capture and evidence

The live `municipio.anuncios_runner.update` result was `ok`, with 387 unique
rows, 387 publication dates, 387 pending classifications, two Gestiona clicks,
`truncated: false`, and `complete: true`. The final union contains 21 Gestiona
records, 143 current archive records, one older index item, 211 distinct records
remaining from the 350-item historical detail after cross-source deduplication,
and 11 dedicated BOP articles. The Atom entry duplicates the older index item;
the employment list is empty. The union's explicit publication-date range is
2006-01-01 through 2026-12-03.

Twenty raw page responses were preserved in `evidence/source_pages/`, indexed
by `evidence/source_pages/index.json`: three Gestiona pages, six municipal
listing/feed/detail pages, and the 11 BOP article pages. Runner output and
state are in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
All result URLs are absolute public HTTP(S) links. No source exposed a separate
reliable planning/project inventory: occasional planning announcements remain
in the notice capture, while `proyectos.enabled` and `licencias.enabled` stay
false. Scheduled ingestion is disabled and missing-coordinate jitter is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_valdetorres` — 9 tests passed, including a non-urbanism notice, multi-page Gestiona union, dated image notice, Atom update-date semantics, and failure/truncation handling.
- Live local capture through `municipio.anuncios_runner.update` with
  `manifest._output_dir` set to `evidence/` — 387 rows, complete.

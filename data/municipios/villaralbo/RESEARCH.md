# Villaralbo — INE 49261

Verified live on 2026-12-06. The municipality's official electronic sede is
Gestiona. The shared `municipio.gestiona_board` reader captures its public board
without subject, category, or date filtering. This capture is a current-board
snapshot; the public board does not expose a past-announcements archive.

## Official sources checked

- [Municipal website](https://www.villaralbo.es/) — HTTP 200; its navigation links
  to the electronic sede, a municipal “Tablón de anuncios” section, and the
  urbanism section.
- [Electronic sede information page](https://villaralbo.sedelectronica.es/info.0)
  — linked from the municipal website. A direct anonymous request redirected in
  a loop, so the information page itself was not read; the public board URL below
  works without login.
- [All notices, electronic board](https://villaralbo.sedelectronica.es/board/)
  — HTTP 200, one notice, no “Mostrar más”/pagination control. Shared reader
  returned `clicks: 0`, `truncated: false` and `complete: true`.
- [Bandos board](https://villaralbo.sedelectronica.es/board/974e6d5e-f59b-11de-b600-00237da12c6a/)
  — HTTP 200, one notice; it is the same bando shown by the all-notices board,
  not an additional record.
- [Municipal “Tablón de anuncios” archive](https://www.villaralbo.es/seccion/tablon-de-anuncios/)
  — HTTP 200. Its sole displayed article is a sports-reservation service page,
  not a public notice; it exposes no second notice list or archive pagination.
- [Urbanism and environment section](https://www.villaralbo.es/seccion/ciudadania/urbanismo-y-medioambiente/)
  and [normativa urbanística page](https://www.villaralbo.es/normativa-urbanistica/)
  — public informational pages. They link to the Normas Subsidiarias and
  ordinances, but do not expose an updated project/expediente feed. Thus
  `proyectos.enabled: false`; no planning projects or geometries are inferred.
- Linked [Pleno transparency section](https://villaralbo.sedelectronica.es/transparency/639ebe2b-77f1-437c-b131-a960770c1211/)
  and [ordinances section](https://villaralbo.sedelectronica.es/transparency/91fb0afd-720b-4f0a-8211-9d2a8789a412/)
  — HTTP 200; document collections (meeting agendas/minutes and regulations),
  not notice boards. The [overall transparency portal](https://villaralbo.sedelectronica.es/transparency/)
  is likewise a categorized document archive, not a municipal notice feed.
- The general [Boletín Oficial de la Provincia de Zamora](https://www.diputaciondezamora.es/)
  is a separate provincial gazette, not a dedicated Villaralbo mirror; it is
  outside the municipal notice capture. No dedicated Villaralbo issue archive
  was found.

## Captured notice and metadata

The live board returned one notice:

- **Bando Prohibición tocar llaves de corte red de abastecimiento** — published
  `2019-02-02`; expediente `1/2019`; procedure “Procedimiento Genérico”; original
  category “Bandos”; description “Prohibición de tocar las llaves de corte de
  red de abastecimiento”. The official record is
  [preview-document/a3ae36ab-d83b-48c7-9f2e-0e0e43180d32](https://villaralbo.sedelectronica.es/preview-document/a3ae36ab-d83b-48c7-9f2e-0e0e43180d32).
  The board lists no separate attachment links. The preview page (HTTP 200)
  identifies the file as PDF and provides “Descargar una copia” from the same
  official page. It gives document creation date `2019-02-01`; this is distinct
  from the board's publication date and is not substituted for it.

This is a non-urbanism notice and remains pending classification. The board
includes the publication date and end-date column in its layout, but no end date
was supplied for this row. No date was inferred.

## Coverage and validation

- Scope captured: all items on the current official Gestiona board; the separate
  Bandos view was checked and deduplicated as the same item. No keywords,
  categories, or dates were used to filter capture.
- The board's empty/history route is not publicly advertised; the live board
  confirms one current record but provides no historical archive. Expired
  notices not currently shown cannot be recovered from this source, so coverage
  is current-public-board only.
- Live local capture through `municipio.anuncios_runner.update` on 2026-12-06:
  status `ok`, 1 row, 0 pagination clicks, `truncated: false`, `complete: true`.
  Evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_villaralbo`: 2 tests passed, including retention of
  a non-urbanism bando and traversal of a synthetic second page to a confirmed
  hidden pager.
- `licencias.enabled`, `schedule.enabled`, and `geocode.jitter_missing` are
  false. No coordinates or dates have been fabricated.

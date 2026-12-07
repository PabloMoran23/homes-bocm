# Purullena: source research

Capture reviewed on 2026-12-06. The municipality is Purullena (INE `18167`),
Granada, Andalucía.

## Official notices

The official municipal site's [Tablón de anuncios](https://www.purullena.es/ayuntamiento/tablon-de-anuncios-00001)
redirects to the [Purullena Gestiona notice board](https://purullena.sedelectronica.es/board/).
The shared Gestiona reader is configured for that board. The site homepage also
links to this same board, so it is a mirror/link, not a second list to merge.

The live read visited the board's first page and found **6 notices, 0 pagination
clicks, 0 failed pages**. There was no “Mostrar más” control or archive link in
the returned listing, and the shared reader marked the read complete
(`truncated: false`). The capture has six globally stable Gestiona IDs and
preserves each preview-document URL, title, expediente, procedure, source
category, description, and explicit publication date. All six publication
dates were present and parsed as ISO dates, ranging from `2024-02-01` to
`2026-11-09`. Five rows have category `Anuncios`; one has
`Ordenanzas y reglamentos`. The procedure values include `Gestión de Archivo y
Documentación`, `Encargos a Medios Propios`, and `Aprobación o Modificación de
Ordenanza Fiscal Reguladora`. No end dates were shown.

The municipal [Participación > Anuncios](https://www.purullena.es/participacion/anuncios/)
page is a separate CMS content page, not the linked electronic board. At review
it exposed one older article, “PROYECTO TECNICO CALIFICACION AMBIENTAL FABRICA
DE ETIQUETAS”, dated `2023-06-22`, and no pagination or archive controls. Its
article link is
[the notice detail](https://www.purullena.es/participacion/anuncios/PROYECTO-TECNICO-CALIFICACION-AMBIENTAL-FABRICA-DE-ETIQUETAS/).
It is not represented as a second notice-board feed. The site has no distinct
official gazette. The general [Boletín Oficial de la Provincia de Granada](https://bop.dipgra.es/)
and the independent [Perfil del contratante](https://www.purullena.es/ayuntamiento/perfil-del-contratante/)
are useful links, but are separate feeds, not dedicated mirrors of the
municipal board, and are outside this capture.

The sede's [Portal de transparencia](https://purullena.sedelectronica.es/transparency)
and [Urbanismo, obras públicas y medio ambiente section](https://purullena.sedelectronica.es/transparency/4bc57808-3869-4f00-8cae-9ae5a0934921/)
were reviewed. They are category-based document catalogues (the urbanism area
showed 21 planeamiento documents), not a dated notice list or archive; they
were not merged into the notice capture. Source HTML snapshots for the board,
the municipality's linked board URL, the older CMS page, transparency index,
and urbanism section are in `evidence/source/`.

## Planning and licences

The municipal [Plan de ordenación urbana page](https://www.purullena.es/ayuntamiento/plan-de-ordenacion-urbana/)
contains generic explanatory text and one linked PDF. The PDF is the 10 March
2021 BOP page about creating Purullena's Registro Municipal de Instrumentos de
Planeamiento; it does not contain a current project feed or the plan itself.
The source page's link is preserved in the page snapshot, and the PDF is saved
as `evidence/source/purullena-plan-acuerdo-2021.pdf`.

The [Ministry of Housing and Urban Agenda municipal planning dataset](https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/2024_06_27_andalucia.pdf)
identifies Purullena's in-force general instrument as Normas Subsidiarias from
1998. This is a static plan-status dataset rather than a publication feed.
No reliable public feed of current planning projects was found, so
`proyectos.enabled` is false. No public register of granted licences was
verified, so `licencias.enabled` is false. The manifest also keeps the schedule
disabled and `geocode.jitter_missing` false.

## Live capture result

`municipio.anuncios_runner.update` ran against the configured live board with
`manifest._output_dir` set to `evidence/`:

- Status: `ok`; notices: `6`; pagination clicks: `0`; `truncated: false`.
- State: `complete: true`, `rows: 6`, board URL
  `https://purullena.sedelectronica.es/board/`.
- Dates: `2024-02-01`, `2025-01-20`, and `2026-05-05` (three records),
  `2026-11-09`.
- Coverage is the complete current list exposed by the linked official
  Gestiona board at capture time. The board does not expose a public archive
  control; historical retention beyond the listed notices is not claimed.

The live JSONL and state are in `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json`. The adapter tests exercise a two-page response
and a non-urbanism notice without network access.

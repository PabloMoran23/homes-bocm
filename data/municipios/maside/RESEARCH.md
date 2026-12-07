# Maside — INE 32045

## Notice sources and scope

- Official municipal notice board: [https://maside.sedelectronica.gal/board/](https://maside.sedelectronica.gal/board/). The seat identifies itself as an esPublico Gestiona site. The shared `municipio.gestiona_board.read_board` reader is used so original titles, categories, procedures, descriptions, expediente values, publication dates and document preview URLs are retained without filtering.
- The public seat home page links directly to the board and shows a “Máis publicacións” preview. The dedicated `/board/` page was also read; it exposed five notice rows and no paging control or archive link in this live capture. The homepage preview was not treated as a separate feed because those links are a subset of the board.
- Checked the municipality website’s [Bandos](https://concellodemaside.gal/bandos/) page. It is a static page containing a small historical set of bandos, not a paginated notice board or a mirror of the current electronic board. It provides no additional structured current notices. It is useful context, but not merged as a separate notice feed.
- The seat links a separate contractor profile, and notices cite the [Boletín Oficial de Ourense](https://bop.depourense.es/). The general provincial gazette and independent procurement service are outside this municipal-board capture; no dedicated Maside BOP archive was found.
- Checked the official municipal [Proxectos](https://concellodemaside.gal/proxectos/) page and the published urban-planning references. These show project/news content and a historical reference to the 1985 Normas Subsidiarias, but no reliable current municipal planning feed or structured project inventory. `proyectos.enabled` is therefore false. `licencias.enabled` and `schedule.enabled` are false, and `geocode.jitter_missing` is false.

## Live capture

Capture was run with the shared `municipio.anuncios_runner.update` against this manifest, with `manifest._output_dir` set to the provided `evidence/` directory. The reader visited one list page, `https://maside.sedelectronica.gal/board/`, and completed with no pagination clicks, loop, cap, or failed page. It returned 5 notices, all with unique Gestiona document IDs and absolute official preview URLs. Output is preserved in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

All five rows exposed original procedure, category, description, expediente, and explicit publication date:

| Publication date | Procedure | Category |
| --- | --- | --- |
| 2026-11-20 | Aprobación ou Modificación de Ordenanza Fiscal Reguladora | Anuncios |
| 2026-11-06 | Procedemento Xenérico | Anuncios |
| 2026-11-04 | Padrón Fiscal | Ordenanzas e regulamentos |
| 2026-10-29 | Elaboración e Aprobación do Orzamento | Anuncios |
| 2025-01-03 | Acceso á Información Pública | Anuncios |

No end dates or attachment links were listed in the board rows. The linked preview-document URL is retained for each notice. The board capture was complete according to the exposed page (no archive/pager was offered); it does not claim coverage of the general provincial BOP or separate contractor profile.

## Validation

`python -m unittest municipio.test_maside` passes with the specified local Python environment. Tests cover a non-urbanism employment notice, stable IDs, original catalogue metadata, ISO conversion of an explicit date, and a two-page reader fixture.

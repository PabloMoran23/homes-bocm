# Benavides (INE 24015)

## Official notice sources

- Municipal electronic notice board: <https://aytobenavides.sedelectronica.es/board/>.
- Official seat/home page, which links to the board and shows recent board entries: <https://aytobenavides.sedelectronica.es/>.
- The board is a Gestiona `*.sedelectronica.es` board. `anuncios.enabled: true` and the explicit official `anuncios.board_url` use the shared `municipio.gestiona_board.read_board` reader. It captures all exposed categories without filtering.
- The home page presents a “Más publicaciones” teaser control and links to the dedicated board. The dedicated `/board/` page was the full list exposed on the live read (2026-12-06); it returned eight notices, zero additional-page clicks, and `truncated: false`. No further pagination control was present on that dedicated list. Example captured non-urbanism publications include jury-candidate lists, a tax-collection notice, and an employment notice.
- Live metadata included a stable Gestiona document UUID, absolute preview-document URL, title, expediente, procedure, original category, description, and publication date. Publication dates observed ranged from 2025-02-18 to 2026-11-24. No end dates were present in this read. No dates are inferred by the adapter.
- The seat also exposes a category named “Archivo”, but it links to the “Solicitud de Consulta de Fondos del Archivo” administrative procedure, not an archive of published notices. No public historical board archive was exposed through the pages inspected. The current board is the captured source.

## Municipal mirrors and other feeds

- The municipal website is <https://www.aytobenavides.es/>. Its legal notice says that official authenticity belongs to texts published in official bulletins and municipal notice boards. The seat board above is the online municipal board found through the official site.
- The Diputación de León's general BOP is <https://bop.dipuleon.es/>. It publishes Benavides-originated official notices (for example, municipal budget and other announcements) but is a general provincial gazette, not a Benavides-dedicated board or issue archive, so it is outside this municipal capture. The municipal board itself links/captures notices where posted. The BOP is a useful supplemental source for legally required provincial publications.
- The electronic seat's “Perfil de contratante” is a link to a procurement service, a separate feed. It is not included in the municipal notice capture. Any public tenders posted on the municipal board are included there.

## Planning and other output coverage

The seat lists urbanism procedures (including applications for planning approval, urban planning certificates, and urban permits); these are service forms rather than a reliable public register/feed of adopted or pending plans and projects. The municipality's public website did not expose a separately verifiable planning inventory in the pages checked. Accordingly, `proyectos.enabled: false` is intentional and coverage is unavailable for a dedicated planning/project feed. Urbanism notices published on the board remain included in announcements. No coordinates or dates are inferred. `licencias.enabled`, `schedule.enabled`, and `geocode.jitter_missing` are false.

## Capture evidence

Live capture was run with the requested local virtualenv using `municipio.anuncios_runner.update` and `manifest._output_dir = evidence/`. The preserved result is `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`: 8 rows, complete, zero pagination clicks, all with `clase: pendiente`. The source was reachable over public HTTPS; no access denial or failed page was observed.

Parser tests exercise the shared reader through the municipal adapter, including a non-urbanism notice and a two-page response. Run with:

```sh
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_benavides
```

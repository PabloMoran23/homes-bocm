# Pinos Genil — research and capture notes

Research and live capture performed 2026-12-06. Municipality: Pinos Genil, Granada; INE code `18157`.

## Notice sources

- **Official electronic board:** <https://pinosgenil.sedelectronica.es/board/>. This is the municipality's Gestiona board and is the configured source. The board presents all current notice categories together; no category, title, keyword, or date filtering is applied. Use `municipio.gestiona_board.read_board`, which follows the Wicket “Mostrar más” sequence and reports truncation on incomplete paging.
- **Municipal website mirror:** <https://www.pinosgenil.es/ayuntamiento/tablon-de-anuncios-00001>. The municipality's home page and the site page identify this as “Tablón de anuncios”; a public GET redirects to the same official Gestiona board at `https://pinosgenil.sedelectronica.es/board`. It is therefore not a separate source to duplicate.
- **Municipal home page reviewed:** <https://www.pinosgenil.es/inicio/>. Its tablón link goes to the mirror above. No second official notice board or municipal gazette archive was exposed there.
- **Participation “Anuncios” page reviewed:** <https://www.pinosgenil.es/participacion/anuncios/>. It contains two old participation/news posts (a 2023 cultural-week item and a 2023 corporation-constitution item), and links separately to the official Tablón de Anuncios. It is a general participation/news section, not presented as an official notice board or gazette; those posts are not substituted for the legal notice board capture.

The municipal site also exposes a **Perfil del contratante** page at <https://www.pinosgenil.es/ayuntamiento/perfil-del-contratante/> that links to contracting in the electronic office. Procurement profile feeds are outside this notice-board capture, as directed. The general **Boletín Oficial de la Provincia de Granada** (<https://bop.dipgra.es/>) and **BOJA** (<https://www.juntadeandalucia.es/boja/>) are useful publication links, but neither reviewed page is a dedicated Pinos Genil municipal board or issue archive, so neither general gazette is mixed into this capture.

## Live result

Ran `municipio.anuncios_runner.update` with the manifest loaded from the project and `manifest._output_dir` set to the supplied `evidence/` directory. Result: `status=ok`, **2 notices**, **0 pagination clicks**, `truncated=false` / state `complete=true`. The board HTML had no “Mostrar más” link, no archive/history selector, and no empty-board condition. Both records retain their official preview-document URL, source ID, expediente, original category, procedure, description, and displayed publication date:

| Title | Publication date | Expediente | Original procedure / category |
| --- | --- | --- | --- |
| `157-PINOS GENIL` | 2026-11-06 | `25/2026` | `Procedimiento Genérico` / `Anuncios` |
| `Guia prevención y actuación en inundaciones` | 2026-10-19 | `990/2026` | `Procedimiento Genérico` / `Anuncios` |

The first is an electoral-census notice, demonstrating that non-urbanism material is retained. The capture evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`; classifications remain `pendiente` for the shared pipeline.

Coverage is complete for the currently exposed active Gestiona board and its municipal website mirror. The board does not expose a public archive of expired notices. Historical publications may exist in general gazettes or contracting services, but those are separate feeds outside this municipal-board scope; this adapter does not claim to collect them. No reliable ongoing municipal planning feed was verified: <https://www.pinosgenil.es/ayuntamiento/plan-de-ordenacion-urbana/> is a static page with plan/reparcelación files rather than a dated planning-publication list. Accordingly `proyectos.enabled=false`; licensing, schedule, and missing-coordinate jitter are also disabled.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_pinos_genil` passed (2 tests). Tests cover preservation of a non-urbanism notice and complete traversal of a deterministic two-page Gestiona fixture.

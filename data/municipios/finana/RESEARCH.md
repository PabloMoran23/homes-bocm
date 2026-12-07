# Fiñana (04045) municipal capture research

## Official sources

- Current official electronic seat and municipal notice board: https://sede.finana.es/board/ . The seat's public home page at https://sede.finana.es/info.0 links to this board. It is an ePublica/Gestiona board and is read with the shared `municipio.gestiona_board.read_board` reader.
- The municipal website also exposes an entity/role listing at https://www.xn--fiana-pta.es/Servicios/cmsdipro/index.nsf/tablon_view_entidad_rol.xsp?p=finana . It is included as a dedicated municipal list, not confused with the contract-profile page.
- Legacy municipal board hosted by Diputación de Almería: https://www.xn--fiana-pta.es/Servicios/cmsdipro/index.nsf/tablonhp_view.xsp?p=finana . The official page identifies itself as the Ayuntamiento de Fiñana notice board and presents year archive groups (including 2026, 2022, 2020 and older years). Its official documentation describes active notices moving into a historical board archive: https://www.dipalme.org/Servicios/cmsdipro/index.nsf/informacion.xsp?documentId=5B4D5ACCE8847FA4C1256CEC002F04FB&p=dipalme . The archived/current municipal mirror is in scope.
- The general BOP de Almería and independent procurement profiles are not captured as separate feeds. They remain useful external references, but are outside this municipal-board capture.

## Live capture

Command: `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/`.

- Current board pages visited: 1 (`https://sede.finana.es/board/`); shared reader made 0 “Mostrar más” requests. Notices captured: 1. Capture state: `complete: false` because the legacy archive was not readable.
- Legacy municipal listing pages visited: 2 requests (the entity/role listing and archive listing URLs above). The server returned HTTP 200 with a human-verification/automated-access challenge, so no legacy records were parsed and no empty result was inferred. The adapter returns current notices with `truncated=true` to retain visible records while communicating the gap.
- Captured notice: “DECRETO 2026-0389 [Resolución PR/2026/164 - Actuación Genérica sin Propuesta]”; published `2026-12-04`; expediente `510/2026`; original procedure `Licencias de Ocupación`; original category `Anuncios`; description `ANUNCIO: CONVOCATORIA PUJA A LA LLANA BARRA NAVIDAD PARA EL DÍA 10 DICIEMBRE, A LAS 13:00 HORAS`. Its official document URL is https://sede.finana.es/preview-document/df2b3442-4002-45a8-834b-38eff5c2ec4b . No publication-end date or attachment link was exposed in the board row.
- `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` preserve the capture output. The live record is pending classification as required.

## Coverage and planning

The legacy board is a verified official municipal mirror with public archives, so its challenge is a real coverage gap. Capture it when public access becomes available; until then the live output is partial. No reliable municipal planning-project or planning-publication feed was found: the official seat offers urbanism applications and procedures, while the verified board notice is a one-off public auction notice. Therefore `proyectos.enabled=false`. Licences, schedule, and missing-coordinate jitter are disabled as requested.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_finana` passes three tests, including a non-urban notice and a two-page shared-reader fixture.

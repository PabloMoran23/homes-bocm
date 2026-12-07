# Montroi / Montroy (INE 46176)

## Official sources and scope

- Municipal e-office and board: <https://montroi.sedelectronica.es/board/>. This is the dedicated municipal Gestiona notice board, served directly by Montroi's official `sedelectronica.es` host. Its navigation exposes one municipal board list. The captured board page had six rows and no “Mostrar más”/pagination control, archive selector, or separate archive list. The shared Gestiona reader followed the board's paging mechanism; it reported 0 clicks and a complete current-board response. No filtering by topic or date is applied.
- The e-office home/index is <https://montroi.sedelectronica.es/info.0>. Its indexed public content displays the same board notices and links to BOP Valencia, BOE, the contractor profile, and transparency. A direct live request to this index redirected repeatedly, while the dedicated board URL returned HTTP 200. Only the dedicated board notices are in capture scope. The general BOP/BOE feeds and independent procurement profile are useful references, not omitted municipal-board sources.
- No separate municipal-board mirror hosted by a diputación or other public authority was found in the official e-office navigation or source research. The Gestiona board is the authoritative mirror used here.

## Live capture (2026-12-07)

Run with `municipio.anuncios_runner.update` and `manifest._output_dir` set to `evidence/`. It wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`; source records retain stable Gestiona document IDs, absolute preview URLs, title, explicit publication date, expediente, procedure, original category and description. All six captured records are pending classification.

| Count | Explicit publication date | Source metadata |
|---:|---|---|
| 1 | 2026-11-25 | “ANUNCIO PUBLICADO BOE EXPTE 1489-2026 FIN EXPEDIENTE DE BAJA DE OFICIO EN EL PADRÓN DE HABITANTES”; expediente 1489/2026; Padrón Municipal de Habitantes; Anuncios |
| 1 | 2026-11-25 | “ANUNCIO PUBLICADO BOE EXPTE 1633-2026 FIN EXPEDIENTE DE BAJA DE OFICIO EN EL PADRÓN DE HABITANTES”; expediente 1633/2026; Padrón Municipal de Habitantes; Anuncios |
| 1 | 2026-11-24 | “ANUNCIO PUBLICADO BOE EXPTE 2354 DE BAJA DE OFICIO EN EL PADRÓN DE HABITANTES”; expediente 2354/2026; Padrón Municipal de Habitantes; Anuncios |
| 1 | 2026-11-23 | “PUBLICACIÓN BOE INICIO EXPTE 2105-2026 DE BAJA DE OFICIO EN EL PADRÓN DE HABITANTES”; expediente 2105/2026; Padrón Municipal de Habitantes; Anuncios |
| 1 | 2026-01-27 | “listas definitivas”; expediente 1654/2024; Procedimiento Genérico; Anuncios; description says final jury lists for 2025 and 2026 |
| 1 | 2026-01-01 | “CALENDARIO_FISCAL_2026”; expediente 2760/2025; Padrón Fiscal; Anuncios |

Total: 6 notices, 0 pages beyond the initial board response, `truncated=false`. Publication dates above are those explicitly shown by the board. The reader did not expose a distinct end date or attachment link for these rows; each row does expose its official preview-document page. No categories were excluded, including the non-urbanism fiscal and electoral/padron notices. This snapshot represents the public active board as served on the capture date; no historical archive was offered there.

## Planning, licensing and other municipal links

- The official e-office offers urbanism application forms, including urban-planning information and work-permit applications. These are service forms, not a feed of published projects or granted licences, so `proyectos.enabled=false` and `licencias.enabled=false`.
- The official Ministry of Housing and Urban Agenda planning dataset lists Montroi/Montroy (INE 46176) with a 2007 Plan General: <https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/Comunidad%20Valenciana.pdf#page=13>. DOGV publication evidence describes the plan as definitively approved in 2006 and publication in 2007: <https://dogv.gva.es/datos/2024/12/27/pdf/2024_12971_es.pdf#page=2>. These establish the existing plan but do not expose an authoritative, current municipal project inventory/feed that can be captured as normal project output. Revisit if the Ayuntamiento or Generalitat publishes such an inventory.
- Useful separate official links visible from the e-office: general BOP Valencia, BOE, and the municipal contractor profile. These are not treated as missing notices from the municipal board; the contractor profile is an independent procurement service and the general gazettes are outside this municipal-board capture.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_montroi` passes both deterministic tests. Tests cover a non-urbanism employment notice (retaining its source category without filtering) and a two-page response through the shared Gestiona reader.

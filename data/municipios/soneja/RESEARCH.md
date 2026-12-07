# Soneja — INE 12106

## Official sources and scope

- [Official electronic notice board](https://soneja.sedelectronica.es/board/) — HTTP 200 on 2026-12-06. This is the municipality's Gestiona board; the shared reader captures every listed row without category or date filters and follows its “Mostrar más” Wicket pagination when present. Its initial page displayed one notice and no next-page control, so the live reader reported 0 clicks and a complete capture.
- [Sede transparency portal](https://soneja.sedelectronica.es/transparency) — HTTP 200. It exposes nine subject folders, including “Urbanismo, obras públicas y medioambiente” (250 items), “Normativa” (73), “Ayudas y subvenciones” (37), and “Contratación pública” (30). This is a general categorized document library, not a second notice-board list or a historical notice archive. The board remains the notice source; the folders are useful links for research. The number in each folder heading is the portal's displayed count, not the number captured as notices.
- [Municipal website](https://www.soneja.es/) — official municipal site; it does not expose a distinct online notice list in the verified material.
- The general [Boletín Oficial de la Provincia de Castellón](https://bop.dipcas.es/PortalBOP/) and the separate national procurement profile linked by the sede are not municipal dedicated board archives, so they are outside this capture. Public calls may also appear there; their links remain useful for cross-reference, but their unrelated feeds are not treated as missing municipal board coverage.

## Live announcement capture

On 2026-12-06, `municipio.anuncios_runner.update` ran against the configured official board URL, using the shared `municipio.gestiona_board` reader. It visited the board's first page, found no “Mostrar más” link, and returned `status=ok`, 1 row, 0 pagination clicks, `truncated=false` / `complete=true`. Evidence was written to `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` in the job workspace.

The captured row is an employment notice (the requested non-urbanism coverage): “Enlace a bases, publicaciones y solicitud de participación en el proceso de selección de un agente de Policía local, con carácter permanente (turno libre), y constitución de bolsa de trabajo en 2026”. The source explicitly provides publication date `2026-11-13`, expediente `123/2026`, procedure “Selecciones de Personal y Provisiones de Puestos”, and category “Empleo Público”. It links to the official preview document. The source gives no end date. New capture is marked `pendiente` for subsequent classification.

The board response was readable and not empty, so this is not a blocked or inaccessible capture. The list shows announcements currently in exposure; no historical announcement archive was offered on the board page. This snapshot does not claim that removed historical notices are represented.

## Planning and other feeds

The transparency portal's urbanism folder is a large public document collection, but its landing page does not provide a reliably structured feed of named municipal planning projects or their status. No planning records are synthesized from that folder; `proyectos.enabled` is therefore false, with this coverage limit recorded in the manifest. The same portal includes contract documents, but the municipality's linked general procurement profile is a separate service and is not included in the notice capture. `licencias.enabled` and `schedule.enabled` are false, and `geocode.jitter_missing` is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_soneja` — 2 tests passed. The fixtures cover a non-urbanism employment notice and a two-page Wicket board response with complete pagination.
- Live local capture: `municipio.anuncios_runner.update` — 1 notice, complete, evidence stored under the requested `evidence/` directory.

# Valle de la Serena — INE 06146

## Official sources checked

- Municipal Gestiona notice board: https://valledelaserena.sedelectronica.es/board/ — direct public HTTP 200 on 2026-12-06. It identifies the host as an `espublico gestiona` sede and exposes the municipal notice table and document previews. The shared Gestiona reader returned all three visible rows; the response had no “Mostrar más” control, archive/history control, or additional page. The board is therefore complete for the public list the authority exposed at capture time, but does not establish a historical archive beyond that list.
- Municipal sede home: https://valledelaserena.sedelectronica.es/info.0 — search-indexed official home identifies the “Tablón de anuncios” and links to current municipal notices. A direct HTTP request during verification redirected repeatedly and could not be opened; the board URL itself remains directly accessible and was used for capture.
- Diputación de Badajoz municipal directory: https://www.dip-badajoz.es/municipios/municipio_dinamico/inicio/index_inicio.php?codigo=163 — official general municipality information, no dedicated mirror/archive of the municipal notice board found.
- Diputación employment notice: https://www.dip-badajoz.es/templeo/ofertas/6117 — separate employment service associated with Valle de la Serena. It is not a dedicated mirror of the municipal board and is outside this capture. General BOP issues (https://www.dip-badajoz.es/bop) and independent procurement services are likewise outside scope.

No municipal or Diputación page exposing a reliable project/urban-planning feed was found in the official municipal entry points checked. `proyectos.enabled` is false with that coverage reason; this does not assert that no planning records exist. No public register of granted licences was verified, so `licencias.enabled` is false. Scheduled ingestion is also disabled.

## Capture

The configured source is the municipal Gestiona board at https://valledelaserena.sedelectronica.es/board/. The shared reader was used with no subject, category, or date filtering. On 2026-12-06, `municipio.anuncios_runner.update` returned `status=ok`, `rows=3`, `clicks=0`, `truncated=false`; the saved state records `complete=true`. Thus no pages were omitted or failed in this live read. The page exposed three records:

| Title | Published | Original category | Procedure | File / document |
|---|---|---|---|---|
| ACTA DE JUNTA DE GOBIERNO 2026-0017 [acta] | 2026-11-20 | Órganos de gobierno | Convocatoria de La Junta de Gobierno Local | JGL/2026/16; `4271dcb6-6a2c-482f-a95f-49d39e467f62` |
| ANUNCIO COMUNICACIÓN AMBIENTAL MUNICIPAL CAFÉ - BAR EL TARDEO, CALLE PLAZA, Nº 12 | 2026-03-25 | Anuncios | Declaraciones Responsables o Comunicaciones de Actividades y Espectáculos Públicos | 100/2026; `7c7b7fe4-8556-4026-b0b7-f78464a15253` |
| ANUNCIO COMUNICACIÓN AMBIENTAL MUNICIPAL C DONOSO CORTÉS 11 1º | 2026-03-17 | Anuncios | Declaraciones Responsables o Comunicaciones de Actividad | 89/2026; `a9800841-0b45-47ee-9c91-859f6803a00f` |

The board provides descriptions and individual preview-document links for all three records. It did not provide an end date or a separate downloadable attachment link in the listing response. IDs are the shared reader's stable hash of the official sede host and document UUID. Captures are emitted with `clase=pendiente` for subsequent shared-pipeline classification.

Evidence from the live reader is preserved at `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` in the task workspace. No external writes were made.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_valle_de_la_serena` passes. The deterministic test exercises the shared reader with two pages and verifies that it retains a non-urbanism bando as well as a planning notice, their original categories, and explicit publication dates.

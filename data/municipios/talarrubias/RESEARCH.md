# Talarrubias — INE 06127

## Official sources checked

- [Municipal electronic seat](https://talarrubias.sedelectronica.es/info.0) — identifies the provider as esPublico Gestiona and links to the notice board.
- [Municipal notice board](https://talarrubias.sedelectronica.es/board/) — publicly readable over HTTPS; the official board is the capture source. The public page exposes a searchable notice list. It showed no next-page control during the capture and no distinct archive page or archive link was exposed in the board/navigation checked.
- [Diputación de Badajoz general BOP](https://www.dip-badajoz.es/eli) — useful official publication source, but it is the general provincial gazette rather than a dedicated Talarrubias issue archive or municipal board; excluded from this municipal capture.
- [Diputación de Badajoz Tablón de Empleo](https://www.dip-badajoz.es/empleo/templeo/busqueda.php) — a province-wide local-government employment service (its offer pages identify the entity, e.g. [Talarrubias offer 6044](https://dip-badajoz.es/templeo/ofertas/6044)); useful for employment research but not a dedicated mirror of Talarrubias's complete notice board, so it is not merged into this capture.
- The municipal web presence [talarrubias.info](https://www.talarrubias.info/) is informational; no separate comprehensive notice list or planning inventory was verified there. The old `talarrubias.es` hostname did not pass TLS hostname verification, so it was not used as a source.

## Capture

The live capture used the shared Gestiona reader with `anuncios.enabled: true` and the official `board_url` above. `municipio.anuncios_runner.update` wrote locally to `evidence/` as requested. On 2026-12-05 it returned `status: ok`, 5 rows, 0 “Mostrar más” clicks, `truncated: false`, and `complete: true`. One board page was visited. No access denial, failed page, repeated page, or reader cap was encountered. The board does not display a separate end-date column, so none was inferred. The preview-document URLs below are the exposed official notice links; there were no separate attachment links in the list rows.

All captured notices remain `clase: pendiente`; no topic filter was applied. Original category, procedure, expediente, description and explicit publication date were retained:

| Date | Notice | Category | Procedure | File | Official document |
|---|---|---|---|---|---|
| 2026-11-10 | Anuncio BOP aprobación inicial PPPIF | Anuncios | Encomiendas de Gestión | 43/2026 | [Preview](https://talarrubias.sedelectronica.es/preview-document/37aed2c4-3ae6-47eb-99bf-6f36ade34476) |
| 2026-11-06 | 2026-11-06000000_4378 BOP INICIAL OR TERRAZAS | Anuncios | Disposiciones Normativas | 681/2026 | [Preview](https://talarrubias.sedelectronica.es/preview-document/b9661a90-309e-4357-a035-b03aa2ca8038) |
| 2026-11-06 | documento inicial OR ocupacion dominio públic mesas y sillas y otros elementos | Anuncios | Disposiciones Normativas | 681/2026 | [Preview](https://talarrubias.sedelectronica.es/preview-document/dde65bdc-7850-4c8e-bd15-e0c22b5789d8) |
| 2023-06-30 | Publicación delegaciones de Alcaldía en Junta de Gobierno Local | Órganos de gobierno | Órganos Colegiados | 365/2023 | [Preview](https://talarrubias.sedelectronica.es/preview-document/218ac944-47a0-41e5-96e7-d6dbfc8b6f3a) |
| 2023-06-30 | Publicación nombramiento tenientes de alcalde y miembros JGL | Órganos de gobierno | Órganos Colegiados | 365/2023 | [Preview](https://talarrubias.sedelectronica.es/preview-document/c90ced5c-056c-48eb-b835-d75e93a45a02) |

The two terrace-ordinance rows are separate documents exposed by the board and therefore both retained. Board completeness applies to the public list returned by Gestiona on the capture date; no claim is made for an archive not exposed by the checked interface. If the authority exposes a historical archive separately in future, it should be added as another source.

## Projects and other coverage

No reliable structured municipal planning/project feed was verified. The board does contain a planning-related notice, which stays in the all-subject announcement capture; this is not treated as a project inventory. Therefore `proyectos.enabled: false`. No public granted-licence register was verified (`licencias.enabled: false`). Schedule ingestion is disabled and missing-coordinate jitter is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_talarrubias` — 3 tests passed. Tests cover the manifest, a non-urbanism employment notice with source metadata, and the shared reader's multi-page union behavior.
- Live local capture through `municipio.anuncios_runner.update` — 5 notices, complete, not truncated; output is in the supplied `evidence/` directory.

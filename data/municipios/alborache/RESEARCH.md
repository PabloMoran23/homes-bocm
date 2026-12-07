# Alborache municipal sources

## Notice capture

- Official municipal board: [https://alborache.sedelectronica.es/board/](https://alborache.sedelectronica.es/board/). The seat is hosted on esPublico Gestiona; `anuncios.enabled: true` and `anuncios.board_url` point to this board. `municipio.anuncios_runner.update` uses the shared Gestiona reader and preserves original category, procedure, expediente, description and documented publication date. All captured notices remain pending classification.
- The board response exposed one list with 7 rows on 2026-12-06. There was no “Mostrar más”/`more_results` control, so 0 extra pages were requested; the reader reported `complete: true`, `truncated: false`. No public archive list or separate official municipal mirror was linked from the board page. The board search form exists, but does not expose a public archive endpoint.
- The board covers notices of all subjects, including employment, subsidies, budget and fiscal information. This capture did not use a subject/date filter. General provincial publication services are separate sources and are not included as feeds; some board entries link to BOP publications, which remain captured through their municipal board records.
- Useful separate official publication services: [Boletín Oficial de la Provincia de Valencia](https://bop.dival.es/) and [Diari Oficial de la Generalitat Valenciana](https://dogv.gva.es/). They are not dedicated Alborache board archives, so they are not unioned into this municipal capture.

### Live capture evidence (2026-12-06)

The requested run completed with `status: ok`, 7 rows, 0 pagination clicks, and no truncation. Raw first-page HTML and the runner outputs are preserved under `evidence/`: `alborache-board-page-1.html`, `anuncios.jsonl`, and `anuncios_state.json`.

| Date (ISO) | Title | Category | Procedure | File / expediente |
|---|---|---|---|---|
| 2026-12-02 | Anuncio de aprobación inicial del Presupuesto 2027 | Presupuesto | Elaboración y Aprobación del Presupuesto | 725/2026 |
| 2026-11-20 | Publicación del BOP sobre plan estratégico de subvenciones 2026-2028 | Ayudas y Subvenciones | Concesión de Subvenciones | 668/2026 |
| 2026-11-17 | Acta conserje baremación y listado final | Empleo Público | Selecciones de Personal y Provisiones de Puestos | 464/2024 |
| 2026-11-06 | Anuncio de la Resolución de Alcaldía 425/2026 de nombramiento de arquitecto técnico | Empleo Público | Selecciones de Personal y Provisiones de Puestos | 236/2026 |
| 2026-10-28 | Acta_23_octubre_arquitecto_tecnico_correccion_bolsa | Empleo Público | Selecciones de Personal y Provisiones de Puestos | 236/2026 |
| 2026-07-31 | PUBLICACIÓN BOP BASES SUBALTERNO | Empleo Público | Planificación y Ordenación de Personal | 80/2026 |
| 2026-01-09 | CALENDARIO FISCAL 2026 - ALBORACHE | Anuncios | Procedimiento Genérico | 24/2026 |

The board response explicitly supplied all seven publication dates, categories, procedures, descriptions and expediente numbers above. It supplied no end dates or attachment links in the listing. Each document preview URL is retained in `evidence/anuncios.jsonl`.

## Planning and licences

No reliable municipal planning/project feed or public, complete register of issued licences was verified. The Generalitat Valenciana planning register and the BOP/DOGV publish official planning instruments or notices, but they are not a verified current municipal project feed; `proyectos.enabled` and `licencias.enabled` are therefore false. The general municipal notice board still captures any planning-related notice that it publishes. Schedule output is disabled. Missing-coordinate jitter is disabled.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_alborache` passed (2 tests). Tests cover a non-urbanism notice with documented metadata and a multi-page Gestiona response with duplicate removal.

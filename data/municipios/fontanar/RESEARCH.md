# Fontanar (19117)

## Official notices

- Primary source: [Sede Electrónica de Fontanar — Tablón de anuncios](https://fontanar.sedelectronica.es/board/).
- The Gestiona home page at [Inicio](https://fontanar.sedelectronica.es/info.0) exposes a three-item tablon teaser; those entries are also on the main board, so it is not a separate source. The main board lists all 8 currently exposed rows. It returned HTTP 200 on 2026-12-06 and had no “Mostrar más” control, no page links, and no archive link. The shared Gestiona reader completed with 0 clicks and `truncated=false`.
- The municipal [fontanar.es home page](https://fontanar.es/) has a separate “Anuncios y avisos” news section for public information notices. It is not the statutory electronic board or a gazette list; no additional official edict list/archive was linked from it. The sede board is the capture source configured in the manifest.
- No dedicated Diputación-hosted Fontanar board or issue archive was found. The [Boletín Oficial de la Provincia de Guadalajara](https://boletin.dguadalajara.es/boletin/) is the general provincial gazette, not a dedicated Fontanar mirror, and is outside this municipal capture. Independent procurement services are likewise outside scope.

### Live capture

Executed `municipio.anuncios_runner.update` with `manifest._output_dir` set to the supplied `evidence/` directory. Result: 8 rows, 0 pagination clicks, complete, all marked `pendiente` for subsequent classification. Evidence copies: `evidence/fontanar-board.html`, `evidence/fontanar-home.html`, `evidence/anuncios.jsonl`, and `evidence/anuncios_state.json`.

All 8 source rows provided a title, publication date, expediente, original procedure, original category, description, and a public Gestiona preview-document URL. No end date was exposed. Dates span 2022-12-02 to 2026-12-02:

| Fecha | Título | Categoría | Procedimiento | Expediente |
| --- | --- | --- | --- | --- |
| 2026-12-02 | Anuncio BOP Bolsa Auxiliar Vivienda Tutelada | Empleo Público | Selecciones de Personal y Provisiones de Puestos | 1951/2026 |
| 2026-11-24 | Anuncio de la convocatoria | Órganos de gobierno | Convocatoria de El Pleno | PLN/2026/8 |
| 2026-11-24 | DECRETO 2026-1018 [Decreto de la convocatoria] | Órganos de gobierno | Convocatoria de El Pleno | PLN/2026/8 |
| 2026-11-18 | Censo electoral Fontanar | Anuncios | Elecciones | 1918/2026 |
| 2026-10-30 | SAL-Nº 237_2026_AYTO. DE FONTANAR_ANUNCIO COBRANZA_2027 | Anuncios | Acceso a la Información Pública | 1958/2026 |
| 2026-02-06 | pdf2026_323 | Empleo Público | Planificación y Ordenación de Personal | 39/2026 |
| 2025-02-13 | Notificación_RE 2025-313 | Anuncios | Elecciones | 304/2025 |
| 2022-12-02 | CERTIFICADO ACUERDO PLENARIO PLAN ANTIFRAUDE AYUNTAMIENTO DE FONTANAR | Anuncios | Convocatoria de El Pleno | PLN/2022/7 |

The public board presents the currently exposed list, not a historical archive. No older-page/archival interface was exposed during the live capture, so historical notices no longer exposed by the board are not covered.

## Planning / projects

- Verified official regional source: [Junta de Comunidades de Castilla-La Mancha — Registro de PAU de Guadalajara](https://urbanismo.castillalamancha.es/registros/pau-gu). Its public table contains 12 Fontanar-specific Programas de Actuación Urbanizadora, each linked to an official detail page. The adapter captures the whole Fontanar subset, deduplicated by stable detail URL. Dates shown in the table are retained as `fecha_registro` (not interpreted as publication or approval dates); they span 2000-11-08 to 2006-11-17. This is a verified project feed, so `proyectos.enabled=true`.
- One detail record was checked at [PAU del Sector 5](https://urbanismo.castillalamancha.es/registros/pau/pau-del-sector-5-de-suelo-urbanizable-residencial). The register does not supply project geometry, so the resulting records have no coordinates and are `publication_ready=false`.
- The municipal [Urbanismo information](https://fontanar.es/servicios-municipales/) explains how to request planning and licence information but does not publish a public licence register. The website search did not expose a municipal feed of current licences; `licencias.enabled=false`.

## Configuration and limits

- `codigo_ine`: `19117`; province: Guadalajara; autonomous community: Castilla-La Mancha.
- `schedule.enabled=false`; `geocode.jitter_missing=false`.
- Board access succeeded. Coverage is complete for the currently exposed Gestiona list and partial for historical exposure because no archive is offered. The BOP general archive and separate procurement services were not counted as municipal board gaps.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_fontanar` passed (2 tests). Tests cover capture of a non-urbanism notice, a second board page, and deterministic Fontanar filtering/date parsing in the PAU register.

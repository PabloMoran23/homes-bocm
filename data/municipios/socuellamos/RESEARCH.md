# Socuéllamos: municipal notice and planning sources

## Notice boards

The municipal website states that its old eTablón contains notices through 23 June 2024 and that later notices are on the electronic-sede notice board. Its eTablón page says the board publishes Ayuntamiento notices and notices sent by other public administrations where the law requires publication. The official page links both boards:

- [Municipal eTablón information and links](https://www.socuellamos.es/tablon-electronico-etablon)
- [Current Gestiona notice board](https://socuellamos.sedelectronica.es/board/)
- [Former Diputación-hosted municipal eTablón](https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=026)
- [Municipal home page, identifying the eTablón cutover](https://socuellamos.es/)

The current board was read with the shared Gestiona reader. It returned 19 notices after the initial page and one “Mostrar más” request. Its records include employment, general notices, grants, ordinances and public-information edicts. The adapter does not restrict subjects, categories or dates. The legacy board is queried with the municipal entity parameter `026`; the current list and its public “Ver Histórico” view were both visited. The legacy pager was disabled in both views. The legacy capture returned one record; its displayed validity is 2023-12-12 through 2026-12-11. The source exposes its PDF name (`22255.pdf`) through a JSF download action rather than a direct attachment URL.

Live capture ran on 2026-12-07 local time through `municipio.anuncios_runner.update`, with output directed to `evidence/`. It wrote 20 notices: 19 from Gestiona and one from the dedicated Diputación eTablón. Combined source visits were the current board page plus one AJAX page, then the legacy board page and its historical-view JSF request (three recorded reader actions). The final state reports `complete: true`, `rows: 20`, and `truncated: false`. For the 19 Gestiona rows, explicit publication dates span 2025-01-15 to 2026-12-04; 19 rows include expediente, procedure, category and description. The legacy row supplies procedure/origin, category, description, document filename and explicit validity dates. Current Gestiona attachments are linked through their official preview-document URLs. All rows remain pending classification.

The old eTablón is an official municipal mirror, so it is included. The general [Boletín Oficial de la Provincia de Ciudad Real](https://bop.dipucr.es/) and the separate procurement profile are useful references but are not dedicated municipal-board archives and are outside this capture. The municipal homepage also links the [contractor profile](https://socuellamos.es/perfil-contratante) and [transparency portal](https://socuellamos.es/portal-de-transparencia); these are separate services, not replacements for the two official notice boards.

## Planning feed

The Ayuntamiento publishes official planning inventories on five municipal pages. They were fetched successfully and retained as the normal project feed, separate from announcements:

- [Normas subsidiarias de planeamiento](https://www.socuellamos.es/normas-subsidiarias-de-planeamiento)
- [Modificaciones de las normas subsidiarias](https://www.socuellamos.es/modificaciones-de-las-normas-subsidiarias)
- [P.A.U. Programa de actuación urbanística](https://www.socuellamos.es/pau-programa-de-actuacion-urbanistica)
- [Estudio de detalle](https://www.socuellamos.es/estudio-de-detalle)
- [Plan Parcial de Mejora](https://www.socuellamos.es/plan-parcial-de-mejora)

These pages give named plans, explicit approval/status text and document links where published. Dates are preserved only when explicitly stated in the source text; missing dates and geometry remain empty. The municipal pages warn that some information is not online or must be consulted at the Ayuntamiento. The feed is therefore an online inventory, not a complete case-file archive. The live parser returned 27 project records after excluding table headings; outputs are not publication-ready and have no verified geometry. No public licensing register was verified, so licenses are disabled. Schedule capture is disabled and missing-coordinate jitter is false.

## Verification

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_socuellamos` passes five tests, including a non-urbanism notice, two-page Gestiona pagination, legacy date/metadata parsing, planning-date parsing and incomplete-source reporting.

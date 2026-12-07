# Arroyo del Ojanco — INE 23905

## Official notice sources

- Municipal information portal: https://www.arroyodelojanco.es/ — the homepage
  links to the electronic sede's **Tablón de Edictos** at
  https://arroyodelojanco.sedelectronica.es/board/.
- Official municipal notice board (Gestiona):
  https://arroyodelojanco.sedelectronica.es/board/ — HTTP 200 on 2026-12-06.
  The page identifies itself as “Tablón de anuncios” and exposes the board table
  with title, expediente, procedure, category, description and publication date.
  Its selector said “Mostrando: Todos”. The captured page had three rows, no
  “Mostrar más”/pagination control and no link to an archive or historical list.
  The board URL is configured for the shared Gestiona reader, which follows its
  Wicket “Mostrar más” control if additional pages are exposed on a later read.
- Evidence from the live run is in the job evidence directory:
  `evidence/board.html` is the fetched board page;
  `evidence/anuncios.jsonl` contains the captured rows, including source URLs
  and original board metadata; `evidence/anuncios_state.json` records the reader
  result (`complete: true`, 3 rows, 0 clicks).

## Live capture inventory

Ran `municipio.anuncios_runner.update` on 2026-12-06 with
`manifest._output_dir` set to the job's `evidence/` directory. Result: `ok`, 3
notices, 1 page visited (the board's initial page), 0 pagination clicks,
`truncated: false`. All rows remain `clase: pendiente`; no topic, category or
date filtering was applied. Source supplied no end dates or attachment links in
the table, so none were added.

| Publication date | Original title | Expediente | Procedure | Original category |
| --- | --- | --- | --- | --- |
| 2026-12-04 | Acta Pleno 26 noviembre 2026 | 96/2026 | Procedimiento Genérico | Órganos de gobierno |
| 2026-11-30 | PUBLICACION INFORME RESULTADO SELECCION 1º PUESTO ADMINISTRATIVO PROGRAMA IMPULSA-T JAÉN | 189/2026 | Subvenciones Solicitadas a Otra Administración | Anuncios |
| 2026-05-27 | PUCLICACION TABLON Subvenciones del Área de Igualdad, Politicas Sociales y Juventud | 1556/2025 | Subvenciones Solicitadas a Otra Administración | Ayudas y Subvenciones |

Every row has a document UUID and a stable `gestiona-` identifier derived by
the shared reader from the official sede host and document UUID. The board
exposed only the currently listed entries during this read. It does not expose
an archive on the inspected page, so this capture does not claim historical
board coverage beyond what the official list returns.

## Other official municipal feeds and scope

The inspected municipal homepage and sede expose no separate municipal gazette
or dedicated municipal mirror/archive. The homepage's **Perfil del Contratante**
links to the national procurement platform; that is a separate procurement
service, so it is not included in this municipal notice-board capture. The
Boletín Oficial de la Provincia de Jaén is the general provincial gazette, not a
municipality-dedicated board or issue archive, and is likewise outside this
capture. Useful official links:

- Municipal homepage: https://www.arroyodelojanco.es/
- Official electronic sede: https://arroyodelojanco.sedelectronica.es/board/
- General BOP Jaén archive: https://bophistorico.dipujaen.es/
- BOP Jaén current portal: https://bop.dipujaen.es/

## Planning, licences and schedule

The electronic sede lists Urbanismo y Vivienda procedures, including licence
application forms, but these are not a public register of granted licences or
planning projects. No reliable municipal planning feed was verified from the
official portal/homepage, so `proyectos.enabled` is false. This does not disable
planning-related notices in the all-category notice-board capture. Licence and
schedule ingestion remain disabled; missing-coordinate jitter is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_arroyo_del_ojanco`
  — 2 tests passed. The fixture verifies a non-urbanism employment notice,
  preservation of original category/date values, invalid-date handling, and
  collection across two Gestiona pages.
- Live `municipio.anuncios_runner.update` — `ok`, 3 rows, complete, 0 clicks.
- No writes were made to external sites, deployment, GitHub or databases.

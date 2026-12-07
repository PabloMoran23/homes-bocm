# Fuente de Pedro Naharro — INE 16086

## Official notices

The municipal website hosted by Diputación de Cuenca links to the electronic
municipal notice board. The linked board is Gestiona and is publicly readable:

- Municipal website, Alcaldía information page: https://fuentedepedronaharro.dipucuenca.es/index.php/joomla/saludo-de-alcaldia
  (HTTP 200). Its “Tablón de Anuncios” link points to the municipal seat.
- Official municipal seat: https://fuentedepedronaharro.sedelectronica.es/info.0
  (HTTP 200); its “Tablón de anuncios” link points to
  https://fuentedepedronaharro.sedelectronica.es/board/.
- Official board: https://fuentedepedronaharro.sedelectronica.es/board/
  (HTTP 200, live read 2026-12-06). The board page returned four notices, one
  page, and no “Mostrar más”/pagination control. The shared Gestiona reader
  completed with `clicks: 0`, `truncated: false`, `complete: true`.

The capture was not filtered by subject. It includes a budget notice and three
employment/public employment notices. Source dates and metadata captured:

| Source date | Title | File | Source procedure | Source category |
| --- | --- | --- | --- | --- |
| 2026-12-04 | ANUNCIO APROBACIÓN DEFINITIVA MODIFICACIÓN DE CREDITOS | 204/2026 | Modificaciones Presupuestarias | Anuncios |
| 2026-12-02 | CARTEL | 8/2025 | Subvenciones Solicitadas a Otra Administración | Empleo Público |
| 2026-11-10 | CARTEL PROGRAMA ACTIVO AL EMPLEO CONVOCATORIA 2026 | 142/2026 | Subvenciones Solicitadas a Otra Administración | Empleo Público |
| 2026-11-10 | CARTEL PROGRAMA ACTIVO AL EMPLEO CONVOCATORIA 2026 | 142/2026 | Subvenciones Solicitadas a Otra Administración | Empleo Público |

The third and fourth rows have different Gestiona document UUIDs and URLs, so
both were retained despite matching title, file, description, and date. The
board exposes description and publication date; no end date was exposed for
these rows. Each result includes the absolute document preview URL and a stable
ID derived by the shared reader from the official seat host and document UUID.
The shared capture pipeline marks the four new records `pendiente` for later
classification, retaining the board's original category and procedure.

The board and municipal seat pages were checked for other public lists and
archives. The municipal site points to the same board. The seat menu's
“Archivo” entry is among procedure catalogue areas and resolves to the general
catalogue, not a notice archive; no public historical board/archive listing was
found. The board's only exposed list is its current notice table. The official
municipal information service https://www.bandomovil.com/fuentedepedronaharro
is linked by the municipal website as a citizen information channel, but it is
not presented as a notice board or gazette. The seat's “Perfil de contratante”
links to the independent national procurement platform; it is outside this
municipal-board capture. The general Boletín Oficial de la Provincia de Cuenca
is also outside scope because it is not a dedicated municipal board or issue
archive. Neither is counted as a coverage gap.

## Planning and other output feeds

The official Castilla-La Mancha planning portal explains its regional planning
information system at https://urbanismo.castillalamancha.es/planeamiento and
offers regional planning records at
https://urbanismo.castillalamancha.es/registros. Searches also surfaced
Commission papers concerning the municipality, including the official 2024
regional document at
https://urbanismo.castillalamancha.es/sites/default/files/expedientes/Acta%20CCI%203_2024.pdf.
These are regional records and isolated proceedings, not a verified,
municipality-specific ongoing project inventory with an extractable feed.
Consequently `proyectos.enabled` is false. The municipal notice board remains
the source for any planning notices it publishes. No coordinates or dates have
been inferred. Licences and schedule are disabled; missing-coordinate jitter
is false.

## Validation and evidence

- `python -m unittest municipio.test_fuente_de_pedro_naharro`: 2 tests passed.
  Tests cover an actual-type non-urbanism notice with source metadata and
  multi-page collection by the shared Gestiona reader using deterministic
  simulated pages. The live board currently has only one page.
- Live local capture through `municipio.anuncios_runner.update` with
  `manifest._output_dir = evidence/`: status `ok`, 4 rows, 0 pagination clicks,
  not truncated; all 4 records are pending classification.
- Preserved page snapshots and capture output are in the job's `evidence/`
  directory: `municipal-site.html`, `sede-home.html`, `sede-info.html`,
  `board.html`, `anuncios.jsonl`, and `anuncios_state.json`.
- Evidence directory supplied in the task was initially absent; it was created
  in the workspace for the live capture.

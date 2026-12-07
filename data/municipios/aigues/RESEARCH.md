# Aigües — INE 03004

## Sources checked

- [Municipal homepage](https://www.aigues.es/) — HTTP 200 on 2026-12-06. Its
  “Tablón de Anuncios” link points to the official e-sede board below. The
  homepage also links to the electronic seat, transparency, public consultation,
  and a separate state procurement profile.
- [Sede electronic homepage](https://aigues.sedelectronica.es/info.0) — HTTP
  200. It identifies Aigües and surfaces current board notices. The reader used
  the dedicated board page rather than treating the three-item homepage teaser
  as the complete notice set.
- [Official municipal notice board](https://aigues.sedelectronica.es/board/) —
  HTTP 200. The shared Gestiona reader found 5 notices, 0 “Mostrar más” clicks,
  and no additional page control. The board response has no archive/history
  link or archive page. It returned the currently exposed notices; it does not
  provide a reliable historical archive beyond that exposure list.
- [Example notice preview](https://aigues.sedelectronica.es/preview-document/381beeb3-369e-4b02-a7c2-335a79aae0cd)
  — HTTP 200. The preview exposes its PDF and a “Descargar una copia” route.
  Captured records keep each official preview URL as the document URL.
- [Municipal transparency documents for UE2](https://aigues.sedelectronica.es/transparency/03f62b56-abbe-46c9-9570-7a13f8109430/)
  — HTTP 200. This is a document disclosure page, including material related
  to the UE2 reparcelation, rather than a complete or structured feed of
  planning projects. Its public information notice is also included through
  the official board when exposed there.

The municipal homepage also links a [separate procurement profile at the State
Procurement Platform](https://contrataciondelestado.es/wps/portal/!ut/p/b0/04_Sj9CPykssy0xPLMnMz0vMAfIjU1JTC3Iy87KtClKL0jJznPPzSooSSxLzSlL1w_Wj9KMyU5wK9CMjjbR9g11UDYqK0kMDvY1CXNMi3Cu1HW1t9Qtycx0Buqyw3w!!/).
It is a distinct service, not a dedicated mirror of the municipal notice board,
so it is not included. The general [Alicante Provincial Official Gazette
(BOP)](https://www.diputacionalicante.es/bop/) is likewise a separate feed and
is outside this municipal capture. These can be useful for broader research;
their omission does not make the municipal board capture incomplete.

## Live capture

Ran `municipio.anuncios_runner.update` with the Aigües manifest and
`manifest._output_dir` set to the requested `evidence/` directory. The capture
used the shared Gestiona reader and the official board URL above. The verified
board response was HTTP 200; it exposed 5 notices, had no further-page link,
and the reader reported `truncated: false` / `complete: true`.

Metadata present in the five records:

| Publication date | Original category | Original procedure | Count |
| --- | --- | --- | ---: |
| 2026-12-04 | Anuncios | Convocatoria de El Pleno | 1 |
| 2026-12-04 | Ayudas y Subvenciones | Subvenciones Solicitadas a Otra Administración | 1 |
| 2026-12-01 | Ayudas y Subvenciones | Subvenciones Solicitadas a Otra Administración | 1 |
| 2026-11-05 | Anuncios | Selecciones de Personal y Provisiones de Puestos | 1 |
| 2025-02-13 | Anuncios | Procedimiento Genérico | 1 |

All five include an official preview URL, title, explicit publication date,
procedure, category, description, expediente and stable Gestiona identity. The
capture contains plenary, subsidy, personnel and jury-list notices as well as
any other categories exposed by the board. No date was inferred. The shared
reader marked every new capture `clase: pendiente`.

The board currently exposes only notices shown as active on its page. No
separate public archive was found, so past notices no longer exposed by the
board cannot be enumerated from a verified municipal archive. This is a source
coverage limit, not a failure to traverse the current board. No page failed and
no pagination cap or loop was reached.

Evidence retained locally in `evidence/`: `board.html` (official board response),
`anuncios.jsonl` and `anuncios_state.json` (reader capture and completeness
state).

## Planning and other feeds

No reliable comprehensive project/planning feed was verified. The transparency
page offers UE2 documents but not a structured inventory, and the notice-board
items are already captured as announcements. Therefore `proyectos.enabled` is
false. No public municipal licence register was verified, so `licencias.enabled`
is false. Scheduling is disabled and missing coordinates are not jittered.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_aigues`
passed (3 tests). Tests cover the manifest’s official board configuration, a
non-urbanism notice, retention of original category/date fields, and a
two-page Gestiona response merged without truncation.

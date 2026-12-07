# Entrimo municipal portal research

## Announcement capture

- Official board: [Sede Electrónica de Entrimo — taboleiro](https://entrimo.sedelectronica.es/board/).
- The sede home page also links to the same “Taboleiro de anuncios”; the board uses the ePúblico Gestiona “Mostrar máis” control. No separate board archive or year filter was exposed on the board page.
- The shared `municipio.gestiona_board.read_board` reader visited the initial board page and followed one Wicket AJAX “Mostrar máis” request (2 result pages total). Live capture returned 27 distinct rows, `clicks: 1`, `truncated: false`; `evidence/anuncios_state.json` records `complete: true`.
- The captured rows include the currently listed “030-ENTRIMO” voter count notice and a cyanobacteria information notice, plus ordinances, budget publications, and other notices. No subject filter was applied. Original published categories were retained: 21 “Ordenanzas e regulamentos”, 3 “Anuncios”, 2 “Orzamento”, and 1 “Bandos”.
- Publication dates were present for all 27 rows, parsed as ISO dates. Range: 2010-06-02 through 2026-11-12. The reader retained the source title, date, category, procedure, description, expediente value, and official preview-document URL where supplied. The board rows did not expose separate attachment URLs.
- Output evidence from the live read: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. All 27 new records remain `pendiente` for the shared classification pipeline.
- The official municipal website is [concelloentrimo.es](https://www.concelloentrimo.es/); its urbanism service page describes administrative services but provides no separate public planning/licence register. The EidoLocal municipality profile ([official Xunta guide](https://www.eidolocal.gal/es/guialocal/fichaguia?codigoEELL=32030)) is a local information profile, not a linked mirror/archive for the Gestiona board. The general [BOP Ourense](https://bop.depourense.es/) and separate procurement services were not treated as municipal board feeds.

## Planning feed

- The Xunta's official [SIOTUGA urbanism inventory](https://siotuga.xunta.gal/siotuga/urb?lang=es_ES) has an Entrimo (INE 32030) row for “Plan general de ordenación municipal”, approved 2014-08-29 and adapted to the LOUG. This is a verifiable planning record, so `proyectos.enabled` remains true.
- The official [DOG approval order for the Entrimo PXOM](https://siotuga.xunta.gal/siotuga/documentos/urbanismo/ENTRIMO/documents/27890no000.pdf) documents definitive approval on 2014-08-29 and publication in the DOG on 2014-09-11. The adapter outputs this plan with those documented dates and without invented coordinates or geometry.
- No reliable public register of granted municipal licences was verified. `licencias.enabled` is false. `schedule.enabled` is false because no verified municipal meeting calendar feed was found; `geocode.jitter_missing` is false.

## Validation

- `python -m unittest municipio.test_entrimo` passes using `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`.
- Live `municipio.anuncios_runner.update` completed successfully against the official board with 27 rows and no reported truncation.

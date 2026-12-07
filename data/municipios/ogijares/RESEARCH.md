# Ogíjares: capture research

## Official notice sources

- [Municipal electronic notice board](https://ayuntamientodeogijares.sedelectronica.es/board/) on the Ayuntamiento de Ogíjares Gestiona sede. The full public board, not only the ten items featured on the home page, was read with the shared `municipio.gestiona_board.read_board` reader. It read the initial page and followed two Wicket “Mostrar más” requests. The live capture returned 20 notices, with `truncated=false` and `complete=true`.
- [Municipal Culture Patronato electronic notice board](https://patronatoculturaogijares.sedelectronica.es/board/) is a separate official municipal entity and was checked independently. Its public page reports “No se han encontrado elementos”; the Gestiona reader confirmed the explicit empty state (zero notices, zero pagination clicks). This is treated as a verified empty list, not an access failure.

The adapter unions all records by their stable Gestiona IDs and reports a partial source failure as `truncated=true`, retaining rows from sources that did load. There are no keyword, category, or date filters. The board output keeps the original title, category, procedure, description, expediente, publication date, and document preview URL when supplied. This capture has 20/20 notices dated from `2024-03-18` through `2026-12-03`; original categories are `Anuncios` (11), `Empleo Público` (7), `Ayudas y Subvenciones` (1), and `Urbanismo` (1). Original procedures are retained; all new rows remain `clase: pendiente` for downstream classification.

The public board exposes currently listed notices and has no separate public archive link or older-list control beyond its paginated “Mostrar más” list. Therefore historic notices no longer exposed on that board are outside this capture. The municipal home page [sede information page](https://ayuntamientodeogijares.sedelectronica.es/info.0) points users to this same tablón. The official culture sede's current empty board was also included.

The general [Boletín Oficial de la Provincia de Granada](https://bop.dipgra.es/) and the [BOJA](https://www.juntadeandalucia.es/boja/) contain legally published municipal notices, including planning notices, but are province-wide/regional gazettes rather than a dedicated Ogíjares board or municipal issue archive. They are outside the notice-board union. Useful official mirrors include the BOP-admin [PGOM announcement](https://bop-admin.dipgra.es/publica/buscador-anuncios/anuncio/Aprobacion-inicial-PGOM-de-Ogijares/) and the [BOJA PGOM publication](https://www.juntadeandalucia.es/boja/2026/93/56).

## Planning feed

The Ayuntamiento's [PGOM transparency entry](https://ayuntamientodeogijares.sedelectronica.es/transparency/ec8a3036-101c-4583-abd7-9e7f197c9dca/) is an official, municipality-specific planning publication with ten exposed `preview-document` links. The adapter emits the linked document inventory as the normal project output (`proyectos.jsonl`); it records no dates because the inventory does not document a publication date for those documents and no geometry is provided. Live inventory capture returned 10 linked documents, each linked to the official sede. The PGOM's public-information announcement gives an issue-level date in the gazettes, but that date is not transferred onto individual inventory documents.

Licences are disabled because no public granted-licence feed was verified. Schedule capture is disabled; missing-coordinate jitter is false.

## Evidence and validation

Public source HTML and local output were preserved in the job evidence directory:

- `evidence/main_board.html` (HTTP 200, 39,918 bytes)
- `evidence/culture_board.html` (HTTP 200, 26,267 bytes)
- `evidence/planning_inventory.html` (HTTP 200, 29,922 bytes)
- `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` (20 rows, complete, two “Mostrar más” clicks)
- `evidence/proyectos.jsonl` (10 PGOM document records)

The live read used public read-only HTTP requests. Parser and adapter tests pass with:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_ogijares
Ran 4 tests ... OK
```

# Salvatierra de los Barros — INE 06117

Live research and capture performed 2026-12-06. The municipality's official
Gestiona sede is publicly accessible and exposes its notice board at
https://salvatierradelosbarros.sedelectronica.es/board/.

## Notice sources and coverage

- Official board: https://salvatierradelosbarros.sedelectronica.es/board/ —
  HTTP 200. The shared `municipio.gestiona_board` reader parsed the full listing
  rendered in the response: 7 notices, one page, 0 pagination clicks,
  `truncated: false`. All seven rows have publication dates (2026-01-20,
  2026-10-01, or 2026-10-20), and include title, official preview-document URL,
  expediente, procedure, original category and description. No end dates or
  separate attachment links were exposed in these board rows. Categories span
  Bandos, Ordenanzas y reglamentos, and Presupuesto; examples include a general
  matanzas bando, program rules, and the 2026 natality-aid bases and form.
- The board homepage has a public search form but the fetched response contains
  no “Mostrar más” control or archive/history link. No separate official
  municipal notice archive or dedicated Diputación mirror was found. The
  capture therefore covers all rows exposed by the current official board
  listing; it cannot recover notices no longer exposed there. No keyword,
  category, or date filtering is applied.
- The municipal Bandomovil channel
  https://www.bandomovil.com/salvatierradelosbarros is a municipal information
  channel, but the reviewed page did not identify a dedicated official notice
  board/archive mirroring the sede. It is not treated as an additional notices
  feed. The general Diario Oficial de Extremadura and Diputación procurement
  service are separate feeds, not municipal board mirrors, and are not included
  in this capture.

## Separate planning output

The official SITEX planning register exposes a Salvatierra de los Barros record
at https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=39662 for “Estudio de
Detalle 001” (new alignments at the former municipal weigh station parcel).
SITEX identifies the municipality and a registry deposit date of 2018-04-27;
the adapter does not map that registry deposit to an instrument approval or
publication date, so record dates remain empty. This remains a separate,
non-publication-ready project snapshot with no coordinates or geometry.
Related official planning reference: the Extremadura SITEX municipal plan
registry https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/39084 and DOE
publication of the PGM approval at
https://doe.juntaex.es/pdfs/doe/2009/1860o/1860o.pdf#page=49.

## Evidence and validation

- `evidence/board.html` preserves the live source response. `evidence/anuncios.jsonl`
  and `evidence/anuncios_state.json` are the local output from
  `municipio.anuncios_runner.update` with the manifest output directory pointed
  to `evidence/`.
- Runner result: `status=ok`, 7 rows, 0 clicks, `truncated=false`; state marks
  the listing complete. All captures are `clase: pendiente` for later pipeline
  classification.
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_salvatierra_de_los_barros`: 2 tests passed,
  including a non-urbanism notice and mocked multi-page Gestiona traversal.

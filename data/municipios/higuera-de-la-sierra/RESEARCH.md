# Higuera de la Sierra — INE 21038

## Notice sources and coverage

The municipal official electronic office is the Gestiona site at
https://higueradelasierra.sedelectronica.es. Its official notice board is
https://higueradelasierra.sedelectronica.es/board/. The shared reader visited
that complete public listing on 2026-12-06: 8 notices, 0 “Mostrar más” requests,
`truncated=false`. It returned all eight currently exposed rows. All eight show
the source category “Ordenanzas y reglamentos”; two show procedure “Disposiciones
Normativas” (including the IBI amendment and the urban-planning ordinance), and
the remaining rows show “Otros”. The titles include the IBI tax ordinance,
urban-planning ordinance, rural roads fee, traffic, waste, signs, municipal
housing register, and public-place coexistence ordinance. The IBI notice is a
non-urbanism coverage check.

The board explicitly provides publication dates for all eight rows, from
2013-02-06 through 2023-04-13. It also exposes expediente, description and
`preview-document` URLs; the reader preserves them and the source category and
procedure. The public homepage points to this same board. No archive or separate
municipal gazette was linked from the board. The municipal “Publicaciones
oficiales” page at
https://www.higueradelasierra.es/es/ayuntamiento/publicaciones-oficiales/
showed “Actualmente no hay información”; its “Ver todos” link points back to
the same page. This page was checked and its HTML preserved. The general BOP de
Huelva and separate procurement services were not included because neither is a
dedicated municipal board or issue archive.

The live notice capture was written to `evidence/anuncios.jsonl` and
`evidence/anuncios_state.json`. The state is complete with 8 rows and 0 clicks.
The source HTML is `evidence/higuera_board_source.html`; the municipal
publications page snapshot is `evidence/higuera_publicaciones_source.html`.

## Planning feed and normal project output

The Junta de Andalucía provides a current public list of environmental
resolutions for urban-planning instruments at
https://www.juntadeandalucia.es/medioambiente/daepu/. Its listing is paginated;
the captured run requested pages 1–4 with 1,000 results per page. It returned
two entries for Higuera de la Sierra. Both detail pages and their linked
documents are in `evidence/`.

* “MODIFICACIÓN PUNTUAL DE LOS PLANES PARCIALES PP1 Y PP2 DE LAS NORMAS
  SUBSIDIARIAS DE PLANEAMIENTO MUNICIPAL DE HIGUERA DE LA SIERRA (HUELVA)” —
  expediente DAE/HU/005/25; resolution date 2025-12-02; one linked admission /
  inadmission document dated 2025-12-02. Detail:
  https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/51740
* “PLAN ESPECIAL DE PROTECCIÓN CONJUNTO HISTÓRICO DE HIGUERA DE LA SIERRA
  (HUELVA)” — expediente IAE/HU/001/26; resolution date 2026-02-09; linked
  admission / inadmission document dated 2026-02-09 and Informe Ambiental
  Estratégico dated 2026-05-25. Detail:
  https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/52420

`proyectos.enabled` remains true and the adapter writes these two records as
normal project output, separate from the notice capture. This Junta feed covers
environmental resolutions for planning instruments; it is not a full inventory
of all municipal planning instruments, so the project output is limited to
that defined feed. No dates or coordinates are inferred.

## Implementation and validation

The manifest uses the shared Gestiona reader with `anuncios.enabled: true` and
the official board URL. The adapter class is
`municipio.adapters.higuera_de_la_sierra:HigueraDeLaSierraAdapter`. Notice
records stay pending classification in the shared pipeline. Licences and
schedule are disabled; `geocode.jitter_missing` is false.

Tests run with
`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_higuera_de_la_sierra`:
3 tests passed. They cover a non-urbanism notice, a two-page board traversal,
and parsing of a dated official planning resolution.

# San Leonardo de Yagüe — INE 42164

## Official announcement sources

- The municipal website links to the electronic office: https://sanleonardodeyague.es/.
- The official municipal notice board is the Gestiona board at
  https://sanleonardo.sedelectronica.es/board/. The page identifies the
  Ayuntamiento de San Leonardo de Yagüe and exposes the rows directly. The
  municipal e-sede home page at https://sanleonardo.sedelectronica.es/info.0
  also displays a subset of those same board notices; it is a mirror, not a
  separate list to union with the board.
- The official municipal page https://sanleonardodeyague.es/informacion-de-interes/
  has assorted older documents, aid and employment bases, and plenary
  convocations/minutes (including documents dated 2019–2021). It does not
  identify itself as the official notice board or a complete dated notice
  archive, and presents no pagination or complete-list claim. It is useful for
  historical context but cannot establish a reliable exhaustive publication
  feed. The official board itself exposes no archive link in its navigation.
- The Boletín Oficial de la Provincia de Soria is a general provincial gazette,
  not a dedicated San Leonardo municipal board or issue archive, so it is
  outside this capture. Its municipal notices and the municipal website's
  transparency and procurement services are useful links but separate feeds.

## Live capture

Captured 2026-12-06 using `municipio.anuncios_runner.update` with the manifest
output directory set to the workspace `evidence/` folder. The runner used the
shared Gestiona reader and visited the official board URL above. The board
returned HTTP 200 and eight distinct open notices on its single rendered page;
there was no “Mostrar más”/next-page control, so the reader made zero pagination
requests and reported `truncated: false` / `complete: true`. The e-sede home page
was checked as a mirror and not counted twice. Evidence is preserved in
`evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

All eight records expose an official document preview URL, title, expediente,
procedure, original category, description and explicit publication date. All
have category `Anuncios`, except one whose original category is `Ordenanzas y
reglamentos`. Procedure values are preserved verbatim: `Elaboración y
Aprobación del Presupuesto` (1), `Padrón Municipal de Habitantes` (2),
`Contrataciones` (1), `Licencias Urbanísticas` (1), `Elecciones` (1),
`Planeamiento General` (1), and `Disposiciones Normativas` (1). The documented
date range is 2024-05-08 through 2026-12-04; no end dates were present. The
reader's official `preview-document` URLs are included for each notice. No
separate attachment URL appeared in the listing response.

The capture covers every row currently exposed by the official board regardless
of subject, including the electoral, budget, padrón and contracting notices as
well as urbanism. There is no detected pagination cap or failed page. It does
not claim historical completeness for the miscellaneous municipal website
documents described above, and it does not ingest the unrelated general BOP or
procurement service. No live notice was empty or inaccessible.

## Projects and other feeds

The official site and board show individual planning notices but no reliable,
complete planning-project inventory/feed from which to populate the normal
projects output. The manifest therefore sets `proyectos.enabled: false`; planning
publications on the notice board remain present in the announcement capture.
`licencias.enabled` and `schedule.enabled` are false, and missing-coordinate
jitter is disabled. No coordinates or unrecorded dates are inferred.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_san_leonardo_de_yague`
  — 2 tests passed. Tests cover a non-urbanism notice with original procedure
  and category, and a synthetic two-page Gestiona response with pagination and
  deduplication.
- Live `anuncios_runner.update` — `status: ok`, 8 rows, 0 clicks,
  `truncated: false`; all eight captured records are pending classification.

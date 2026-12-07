# Monterroso — INE 27032

Verified live on 2026-12-07. The official eSede is a Gestiona site on
`monterroso.sedelectronica.gal`. Its notice board is read by the shared
`municipio.gestiona_board` reader. The adapter class remains configured in
`portal.adapter` as required by the municipal pipeline.

## Notice sources

- [Official municipal notice board](https://monterroso.sedelectronica.gal/board)
  — HTTP 200; one page visited in the capture; 3 notice rows; no next-page or
  “show more” control on this detailed list. The public rows include document
  link, expediente, procedure, original category, description, and explicit
  publication date. All 3 were retained, regardless of subject. Dates exposed:
  2026-11-26, 2026-09-18, and 2024-12-27. The non-urbanism notice “Comunicación
  Aytos CERE” (Eleccións / Anuncios) is included.
- [Official eSede home](https://monterroso.sedelectronica.gal/info.0) — HTTP 200;
  its short home-board panel exposes the same 3 notices and a Wicket “Mostrar
  más” control. The shared reader visited one AJAX page and reached the end; the
  detailed `/board` list is used as the capture URL because it exposes all
  source metadata. Home-panel summary duplicates are not added as separate
  records.
- The detailed board page exposes older entries in the same list (including
  2024-12-27); no separate public archive or additional municipal notice list
  was linked from its rendered page. The eSede “Archivo” navigation item is a
  service menu, not a notice-board archive. The municipal [main site](https://monterroso.es/)
  links to the eSede. The [Diputación employment-program lists](https://deputacionlugo.gal/gl/temas/emprego/reforzo_emprego2026/listaxe_postos)
  and the [BOP Lugo](https://deputacionlugo.gal/) are useful related publication
  sources, but the pages found are not a dedicated mirror of Monterroso’s full
  notice board and the BOP is a general provincial gazette; neither is treated
  as an omitted municipal feed. The separate [State procurement profile](https://contrataciondelestado.es/wps/poc?uri=deeplink%3AperfilContratante&ubicacionOrganica=npvgyfVy8EE%3D)
  is likewise outside this notice capture.

The live capture is saved under the supplied local evidence directory:
`evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. It returned 3
notices, 0 clicks on `/board`, and `complete: true`. IDs use the official
Gestiona document UUID and host. Source category and procedure remain as
published; the shared runner marks each new notice `pendiente` for later
classification. No publication or end dates are inferred.

## Planning source and output

- [Xunta SIOTUGA urban-planning register](https://siotuga.xunta.gal/siotuga/urb)
  — HTTP 200; the single row with INE 27032 identifies “Normas subsidiarias de
  planeamento”, approval date 1996-11-27, and status “Planeamento xeral non
  adaptado á LOUG”. This is a verified official planning feed, so
  `proyectos.enabled` remains true.
- [SIOTUGA municipal inventory view](https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=27032)
  — HTTP 200, but the response is an inventory selector shell and does not
  expose project geometry or a project list without further interaction. The
  project output therefore represents the verified general-plan register
  entry only and keeps coordinates and geometry null. The official municipal
  [2024 planning update](https://monterroso.es/2024/10/01/o-concello-de-monterroso-actualiza-a-normativa-sobre-solo-non-urbanizable-de-nucleos-rurais/)
  describes an agreed amendment to the 1996 norms, but does not provide a
  complete machine-readable project inventory.

The local planning capture is `evidence/proyectos.jsonl` (1 record,
`publication_ready: false`). No geometry or date other than the explicit
SIOTUGA approval date is supplied.

## Validation and coverage

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_monterroso`
  — 2 tests passed. Tests exercise an unrelated non-urbanism notice, metadata
  retention, a two-page Gestiona response, and extraction of the official
  SIOTUGA row and explicit approval date.
- Live `municipio.anuncios_runner.update` with the manifest output directory
  set to the provided `evidence/` folder — `status: ok`, 3 rows, complete.
- Partial coverage: no separate public archival board was exposed by the
  official eSede pages checked. The captured `/board` page itself included
  notices dated as far back as 2024-12-27. There was no page cap, failed page,
  access denial, or empty-board ambiguity in the capture.

Licences and schedules remain disabled. Missing geometry is not jittered.

# Covelo — INE 36013

Verified live on 2026-12-06. The public notices capture returned 19 notices and
the shared Gestiona reader reported a complete board snapshot. All 19 were left
`pendiente` for the shared classification pipeline.

## Official notices and related official pages

- [Municipal electronic seat](https://covelo.sedelectronica.es/info.0) links to
  its [Taboleiro de anuncios](https://covelo.sedelectronica.es/board/). The
  board returned HTTP 200 and 19 rows across the categories Anuncios (10),
  Emprego Público (4), Orzamento (2), Órganos de goberno (2), and Axudas e
  Subvencións (1). The reader retained all rows without topic filtering. The
  municipal website links to the seat and an employment-public section; no
  separate notice list/archive was found there.
- The board exposes no “Mostrar más”/next-page control. A request to
  `https://covelo.sedelectronica.es/board/?page=2` returned the same 19 rows,
  consistent with the shared reader documentation that this parameter does not
  paginate. The board showed records dated 2015-09-29 through 2026-11-30; all
  19 have explicit publication dates, category, procedure, expediente and
  description. No row exposed an end date. The shared reader captured the
  official preview-document URL and stable Gestiona document identity for each.
- The municipal [transparency link for planning](https://covelo.sedelectronica.es/transparency/17bf51f9-a7f6-4daa-9c2a-59d995edf26b/)
  returned HTTP 200 and labels its section “7.1. Planeamento urbanístico” with
  63 elements. It exposes a broad document bucket, not a verifiable current
  project inventory with each project's status/identity. For that reason
  `proyectos.enabled` is false pending source-level review of those records.
  The municipal [ordinance transparency section](https://covelo.sedelectronica.es/transparency/bf30a973-c0f2-4a5f-a693-78a5f877bf65/)
  and general [Boletín Oficial da Provincia de Pontevedra](https://boppo.depo.gal/)
  are useful reference pages; the general provincial gazette is outside this
  municipal-board capture. Independent procurement feeds are also outside scope.

## Capture and evidence

`municipio/anuncios_runner.update` was run with the loaded manifest's
`_output_dir` set to the requested `evidence/` directory. Result: status `ok`,
19 rows, zero pagination clicks, `truncated: false`, `complete: true`. The
board HTML and planning transparency HTML responses are preserved at
`evidence/board.html` and `evidence/planning-transparency.html`; the capture
files `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` preserve the
reader output and state. No additional municipal board, public board archive,
or dedicated municipal mirror was found. The public BOPPO notice copies are
not counted as a separate feed because the general BOPPO is provincial.

Licences are disabled because no complete public municipal grant register was
verified. The planning transparency section's 63 unreviewed elements are the
coverage limit for project output; they have not been mistaken for public
notice-board omissions. Schedule capture is disabled and no coordinates are
inferred.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
-m unittest municipio.test_covelo` passed 2 tests. The pagination test exercises
the shared reader against deterministic Wicket response fixtures and confirms
that a non-urbanism notice is retained alongside the next-page record.

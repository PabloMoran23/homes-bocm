# Almadén research

## Notice sources

- [Official Gestiona notice board](https://almaden.sedelectronica.es/board/) is the primary municipal board. It was publicly readable on 2026-12-07. The shared Gestiona reader visited its first page and found 3 notices; no “Mostrar más” page was exposed. Captured original category (`Anuncios`), procedure, expediente, description, publication date, and preview-document URL where supplied. The live examples document 2026-11-16, 2026-12-01, and 2026-12-04.
- [Municipal employment archive](https://www.ayto-almaden.com/empleo-ayuntamiento-almaden.php?Buscar_por=&Desde=&Hasta=&Pagina=1) is a dedicated official employment list linked from the municipal site navigation. All four numbered pages were read, followed by the 47 linked notice detail pages for attachment links. Its 47 records date from 2022-09-02 through 2026-12-01. Publication dates, employment category, article titles, descriptions, and linked attachments were retained when exposed. One 2026-12-01 employment item duplicates a Gestiona notice; it was merged with both source URLs preserved.
- The Gestiona homepage [links to the Diputación de Ciudad Real eTablón specifically for Ayuntamiento de Almadén](https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=084). The page responded publicly and identified the entity. Its current-publications table had no data rows. It exposes “Ver Histórico”; a public JSF postback attempt returned no verifiable historical rows/list. The reader marks this source as a coverage gap (`truncated: true`) rather than treating an unexplained empty table as a complete archive. No Diputación-wide bulletin was substituted for this dedicated municipal mirror.
- The seat also links a [profile of the contractor](https://almaden.sedelectronica.es/contractor-profile-list). The separate procurement feed is outside this municipal notice-board capture. A general provincial gazette is likewise not used as a substitute for the municipal board.

## Live capture and metadata

`municipio.anuncios_runner.update` ran against the manifest with `_output_dir` set to the supplied `evidence/` directory. It wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

- Union: 49 unique notices: 3 Gestiona board rows plus 46 distinct employment-archive rows after merging the one duplicate.
- Pages: 1 Gestiona board page (0 pagination clicks); 4 employment archive pages; 47 article detail pages; 1 dedicated Diputación mirror page. The mirror archive was attempted but could not be verified.
- State: 49 rows, 3 archive-page increments recorded in `clicks`, `complete: false` because the official mirror exposes an unreadable historical view.
- Dates: every captured notice has an explicitly listed publication date. Across the union, dates range from 2022-09-02 to 2026-12-04 and are normalized as ISO `YYYY-MM-DD`.
- Metadata: Gestiona supplies expediente, procedure, category, description, and preview URLs for all three board notices. The employment archive supplies category, detail URL, descriptions, and article attachments where exposed; it does not supply expediente/procedure fields. New rows remain `clase: pendiente`.

## Planning and other coverage

- [Normativa Urbanística](https://www.ayto-almaden.com/normativa-urbanistica-Almaden-15) is a verified municipal planning publication page. It documents the definitive Plan Especial de Protección del Conjunto Histórico Minero (PEPCHM), explicitly dated 2016-06-30, and states approval by the provincial planning commission on 2015-05-04. The adapter writes it separately as one planning project, with linked plan regulations and maps. No reliable project geometry is published, so `publication_ready` is false and geometry is unavailable.
- The site’s “Normativas y Ordenanzas” page says it is being updated and does not provide a reliable planning feed. No broader current planning/project register or public licence register was verified. Licences remain disabled; projects remain enabled for the PEPCHM source; schedule remains disabled; missing-coordinate jitter is disabled.

## Validation

Run with the required local interpreter:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_almaden
```

All 3 tests pass. They cover a non-urbanism notice, Gestiona pagination, and following all numbered employment archive pages.

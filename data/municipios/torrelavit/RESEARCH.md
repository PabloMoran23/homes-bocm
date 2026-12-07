# Torrelavit: official publication and planning sources

Research and live capture completed 2026-12-06. The municipality links its official electronic edict board from the page [Anuncis / Edictes](https://www.torrelavit.cat/ajuntament/anuncis-edictes). That page identifies the service as AOC e-Tauler and links to the Torrelavit entity at [e-Tauler](https://tauler.seu-e.cat/inici?idEns=828770005).

## Notice sources and capture

1. **AOC e-Tauler:** [Torrelavit board](https://tauler.seu-e.cat/inici?idEns=828770005), public JSON list endpoint `https://tauler.seu-e.cat/api/edictes` and its public per-notice detail and signed-evidence endpoints. The API exposes both active and historic notices in its unfiltered listing. The live reader visited all 15 list pages, 354 notice detail records and 354 public signed-evidence records. It captured 354 notices: 11 tagged `ACTIU`, 343 tagged `HISTORIC`. Publication dates were present for all 354, from 2018-02-02 through 2026-12-04; 352 have an explicit withdrawal/end date. The signed evidence supplied a file name and expediente for all 354. All 354 exposed an official edict-document info link; any additional files are retained as attachment links. Original e-Tauler classifications were preserved for all records. The API does not expose a separate procedure field in these records.
2. **Municipal personnel calls:** [Convocatòries de personal](https://www.torrelavit.cat/ajuntament/convocatories-de-personal) is a separate municipal page with a current selection process and its official documents. The reader visited the page and captured seven records (the call and six subsequent notices/resolutions) with nine linked files including forms and annexes. The page has no page controls, and it does not state publication or end dates for these individual records; dates were left empty. No document file names matched an e-Tauler notice file name, so all seven add to the union.
3. **Municipal “Anuncis” news category:** [Anuncis](https://www.torrelavit.cat/actualitat/anuncis) returned HTTP 200 but had no notice entries, article links or pagination at capture time; the page reports its last update as 2023-01-18. It is an empty general website category, separate from the formal edict board. The linked formal board above is the active publication service.

The live `municipio.anuncios_runner.update` run wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` with `manifest._output_dir` set to this workspace's `evidence/`. It returned `status=ok`, 361 union rows, 16 visited lists/pages (15 e-Tauler API pages plus the personnel page), `truncated=false`, and `complete=true`. IDs were unique across the 361 records. New records remain pending classification. A non-urbanism record in the capture is “Concessió de subvencions pels ajuts per a llibres, materials, sortides escolars dirigits a alumnes de I-3 a 4t ESO per al curs escolar 2026-2027.”, published 2026-12-04 and ending 2027-01-04.

The municipal [Perfil de contractant](https://www.torrelavit.cat/ajuntament/perfil-de-contractant) links to the independent Catalan public procurement service. That service is separate from the municipal board and was not treated as a municipal board mirror. The general [Butlletí Oficial de la Província de Barcelona](https://bop.diba.cat/) is likewise a provincial gazette, not a dedicated Torrelavit archive; no dedicated municipal issue archive was found there. Neither is counted as a gap in board coverage.

## Projects and other settings

The official [Projectes inventory](https://www.torrelavit.cat/tramits-i-gestions/projectes) exposes nine named municipal project records, including urbanization projects. The adapter captured all nine as the normal project feed. The listing gives no verified geometry, so records are not publication-ready and coordinates are not inferred. This is a municipal project inventory, not a comprehensive planning-instrument registry; project coverage should be understood at that level.

No reliable public register of granted building or activity licences was verified; `licencias.enabled` is false. No municipal meeting schedule feed was verified; `schedule.enabled` is false. `geocode.jitter_missing` is false. The manifest uses INE code `08287`, province Barcelona, and community `catalunya`.

## Validation

Parser tests pass with:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_torrelavit
Ran 5 tests — OK
```

Tests cover non-urbanism notices, explicit and missing dates, stable IDs, source category and evidence metadata, the multi-page listing, the separate personnel list, and project inventory deduplication.

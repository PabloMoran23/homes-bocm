# Montemolín — INE 06086

Verified live on 2026-12-06. The public municipal notice board returned 96 unique
notices; the capture completed without a pagination or detail-page gap. New
captures are left `pendiente` for the shared classification pipeline. No
planning-project feed, granted-licence register, or public schedule was verified.

## Official notice sources

- [Municipal notice board](https://montemolin.es/tablon.php?ini=0) — HTTP 200.
  The page lists 10 notices at a time and exposes ten archive pages, including a
  final offset at `ini=92`. The reader visited listing offsets 0, 10, 20, 30, 40,
  50, 60, 70, 80, 90, and 92, then fetched all 96 linked notice detail pages at
  `https://montemolin.es/ver.php?pag=<id>`. This includes the public historical
  archive, not just the first page.
- [Official Atom notice feed](https://montemolin.es/atomtablon.php) — HTTP 200,
  20 entries. All 20 document IDs were present in the 96-record paginated board;
  the feed added no notices beyond the board. The feed's legacy `ver_txt.php`
  links resolve to the site home page, so notice details are taken from the
  working board detail URLs.
- [Diputación-hosted municipal Sede entry](https://sede.montemolin.es/portal/entidades.do?ent_id=101&idioma=1&pes_cod=-1)
  links to a dedicated [Tablón Virtual](https://sede.montemolin.es/portal/noEstatica.do?opc_id=268&pes_cod=-1&ent_id=101&idioma=1).
  Its public page reports “No se han encontrado expedientes” and “No se han
  encontrado documentos.” It yielded no additional notices; no login or access
  restriction was bypassed.

The municipal detail records contain title, explicit publication date, body text,
and linked `/repositorio/` files where present. The source does not expose a
separate category, procedure, end date, or expediente for these board rows; those
fields are not inferred. Captured notice IDs are stable hashes of the official
host and the source's document ID. The board and document URLs are retained in
each row.

## Live capture

Ran `municipio.anuncios_runner.update` with the manifest output directory set to
the requested local evidence folder:
`/home/pablo/.local/state/homes-luna-municipios/jobs/montemolin/1/workspace/evidence/`.

- Result: `status=ok`, 96 rows, `truncated=false`, state `complete=true`.
- 96 distinct source document IDs and 96 distinct stable capture IDs.
- Publication dates are explicitly documented for all 96 notices, from
  2016-03-04 through 2026-10-09. No crawl timestamps were substituted.
- All 96 detail pages returned body text. Nine notices expose a linked attachment.
- Every row retains its municipal detail URL and the board URL; attached files
  retain their absolute official URLs.
- Local evidence files: `evidence/anuncios.jsonl` and
  `evidence/anuncios_state.json`.

The board contains notices across employment, tax, electoral, tender, subsidy,
public-information, cultural, and other subjects. No topic/date filter is applied.
The home page also links to the general [BOP announcements](https://montemolin.es/)
and to the [state procurement platform profile](https://contrataciondelestado.es/wps/poc?uri=deeplink:perfilContratante&idBp=thufoT4VCC6mq21uxhbaVQ%3D%3D).
They are separate provincial-gazette and procurement services, not the dedicated
municipal board/archive captured here.

## Planning and other feeds

No reliable public feed of municipal planning projects was verified, so
`proyectos.enabled` is false. The site's public urbanism and transparency links
were not an identifiable, current register of planning projects. `licencias` and
`schedule` are disabled. The adapter does not invent project locations or dates;
`geocode.jitter_missing` is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_montemolin`
  — 3 tests passed, including a non-urbanism employment notice and multi-page
  traversal/detail extraction.
- Live `municipio.anuncios_runner.update` — 96 notices, complete, no source gaps.

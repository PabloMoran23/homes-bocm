# Arenys de Munt: source research and capture

## Official notices

The municipality links its **Tauler d'anuncis** from its official [services and
procedures page](https://arenysdemunt.cat/serveis-i-tramits) and its
[information-official index](https://arenysdemunt.cat/transparencia/informacio-oficial).
Both point to the dedicated AOC e-Tauler for entity `800760009`:
<https://tauler.seu.cat/inici.do?idens=800760009>. The mirror redirects to
<https://tauler.seu-e.cat/inici?idEns=800760009>. The municipal [digital
administration ordinance](https://www.arenysdemunt.cat/media/repository/ajuntament/normativa/ordenances_municipals/BOP_11_10_23_Ordenanca_de_transparencia_i_administracio_digital.pdf)
describes the electronic edict board as the single official board for the
municipality and says publication there is official and authentic.

The board is a public React application backed by the AOC JSON API. Its public
classification catalogue includes employment, contracts, grants, regulations,
urbanism, government and other subjects. The reader sends no category or date
filters. It queries the public `/api/edictes` endpoint with the all-status
filter (`state=0`) and follows the API's page count. This includes active and
finalized items and the three records labelled `NO_VISIBLE` in the API result.
The official RSS endpoint is also exposed at
<https://tauler.seu-e.cat/api/rss?ens=800760009&locale=ca&page=1>; it returned
the active listing, while the API status filter is needed to include the
public archive.

## Live capture

Executed `municipio.anuncios_runner.update` with the manifest's `_output_dir`
set to this job's `evidence/` directory on 2026-12-07.

- Result: `status=ok`, 1,428 rows, 57 pagination advances (58 API pages,
  zero-based pages 0–57), `truncated=false` and `complete=true`.
- Source status labels: 62 `ACTIU`, 1,363 `HISTORIC`, and 3 `NO_VISIBLE`.
  The API separately reports 62 active and 1,366 finalized results.
- Published and removal dates are explicitly present for all 1,428 rows.
  Published dates range from `2018-09-17` to `2026-12-07`.
- Descriptions and stable edict IDs are present for all rows. A source
  classification category is available for 1,262 rows and a document-type
  classification for 1,421 rows. The original classification arrays and
  source status labels are preserved without normalization loss.
- Each row links to its official detail page and the stable official evidence
  endpoint for the edict document. The file/edict number is the source's
  `id_edicte`; the board does not expose a separate expediente field in the
  listing API.
- No gaps, failed pages, loops or page caps were observed. Output evidence is
  in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The BOPB is a general provincial gazette, not a second dedicated Arenys de
Munt board/archive. The municipal ordinance identifies the e-Tauler as the
single official municipal board; therefore the general BOPB stream is not
treated as a missing municipal capture source. It remains useful for finding
official gazette publications: <https://bop.diba.cat/>. Likewise, the
municipal contracting profile is a separate procurement service and is not
part of this notice-board feed.

## Planning and other coverage

The official [urban-planning area](https://arenysdemunt.cat/arees/obres-publiques-i-planejament-urbanistic)
links to a [planning page](https://arenysdemunt.cat/arees/obres-publiques-i-planejament-urbanistic/planificacio-urbanistica),
the [PGOUM page](https://arenysdemunt.cat/arees/obres-publiques-i-planejament-urbanistic/pgoum-darenys-de-munt),
and pages for selected projects and amendments. These are individually
maintained document pages; research did not verify a consolidated, current
municipal planning register with feed semantics. Accordingly
`proyectos.enabled=false`. The PGOUM page links to the Generalitat's
[Registre de planejament urbanístic de Catalunya](https://ptop.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=loadSenseCriteris),
which is a useful separate planning reference, but no municipal-filtered feed
was verified for this adapter. No coordinates or project dates are inferred.

`licencias.enabled=false` because no reliable public granted-licence register
was verified. `schedule.enabled=false` and missing geocodes are not jittered.

# Aranga: sources and capture findings

## Notice sources

1. **Official e-sede notice board:** [Taboleiro de anuncios](https://sede.aranga.gal/sxc/gl/informacion/tablon/). The public interface shows the newest 100 by default and exposes date and text search. A public date-range POST from `01/01/1900` through the capture date returned the entire searchable archive: 288 notice records, with a result count of 288. The adapter fetched each record's public detail page for source metadata and attachment links.
2. **Municipal website archive:** [Taboleiro de anuncios](https://aranga.gal/categoria/taboleiro-de-anuncios/), also reached through the council's `/taboleiro-de-anuncios/` link. This is a separate official archive category with 59 paginated pages; all pages were followed to the end. Captured 578 published entries. Their published category is retained as `Taboleiro de anuncios`.

The two lists are combined and deduplicated by canonical publication URL. The live read visited the e-sede search page, 288 e-sede detail pages, and 59 municipal archive pages (347 HTTP requests total). There were no failed pages, loops, or page caps. `anuncios_state.json` reports 866 rows and `complete: true`.

### Captured fields

- E-sede: 288/288 have explicit publication dates (`2015-04-23` to `2026-11-30`), title, official detail URL, source page, and the published department/procedure. 281 records expose one or more attachment links; the seven without links had no attachment listed on their detail page. The source does not expose a separate notice description field in the list. The public notice identifier from its official URL is retained as `expediente` when available.
- Municipal archive: 578/578 have explicit publication dates (`2015-06-27` to `2026-12-02`), title, canonical article URL, archive page URL, category, and the published excerpt as description.
- No dates are inferred. IDs are deterministic hashes of their globally unique source URLs.

The municipal website archive includes general council notices and news published under this dedicated board category. The e-sede contains official records and documents. Together they are kept as distinct official captures; no subject or date filters are applied to the records themselves.

## Useful related sources outside this capture

- The [BOP da Coruña](https://bop.dacoruna.gal/) is the general provincial gazette, not a dedicated Aranga board, so it is not merged into this capture.
- The council links a [Perfil do contratante](https://contrataciondelestado.es/). This is an independent procurement service, not a dedicated municipal notice board, so it is not merged here.
- The [portal de transparencia](https://sede.aranga.gal/sxc/gl/transparencia/) provides other institutional material, but research did not establish a separate, complete public notice list or archive there.

## Planning and other municipal feeds

- **Verified planning feed:** the council's [PXOM page](https://aranga.gal/pxom/) publishes the Plan Xeral de Ordenación Municipal, its normative and plan documents, and refers to the Xunta's definitive approval of the SUND I3 modification on `2021-02-10`. The normal project output is enabled and records that documented planning action separately from announcements. The [SIOTUGA document](https://siotuga.xunta.gal/siotuga/documentos/urbanismo/ARANGA/documents/27905no001.pdf) is a useful official regional copy. This is a document feed, not a live register of individual construction projects; no expediente geometry is exposed or inferred.
- No reliable public register of granted building or activity licences was verified; `licencias.enabled` remains false.
- No municipal event schedule feed was verified; `schedule.enabled` remains false.

## Validation record

- Deterministic parser tests: `python -m unittest municipio.test_aranga` — 2 tests passed, including a non-urbanism notice and second-page archive handling.
- Live capture: `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/` — status `ok`, 866 notices, 58 archive-pagination transitions, `truncated: false`.
- Evidence output: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

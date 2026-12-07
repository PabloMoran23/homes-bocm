# Periana: municipal notices and planning-source research

## Official notice sources

- **Captured dedicated municipal board:** [Tablón de anuncios de Periana (Diputación de Málaga)](https://sede.malaga.es/periana/tablon-de-anuncios/). The Periana electronic office is hosted at [sede.malaga.es/periana](https://sede.malaga.es/periana); the page identifies itself as the electronic office for Ayuntamiento de Periana. This is a municipal board on a Diputación platform, not the general Diputación gazette.
- **Gestiona endpoint checked:** [periana.sedelectronica.es/board/](https://periana.sedelectronica.es/board/). On 2026-12-05 it returned the official page title “Página deshabilitada” and stated that the electronic office was temporarily inactive. The Diputación-hosted Periana electronic office is a working official alternative and exposes the municipal notices and their public document indexes.
- **Municipal website check:** [periana.es/tablon-de-anuncios/](https://www.periana.es/tablon-de-anuncios/) returned HTTP 202 with an empty body to the read-only request on 2026-12-05. Its content could not be inspected. This is recorded as a source-access limitation; the Diputación mirror above is the accessible official alternative.
- [Boletín Oficial de la Provincia de Málaga (BOPMA)](https://www.bopmalaga.es/) is a general provincial gazette, so it is outside this municipal-board capture. It may contain other Periana publications and is a useful separate reference. No separate procurement service was included.

## Capture behavior and evidence

`anuncios.board_url` points to the dedicated Diputación-hosted Periana board and uses `PerianaAyuntamientoAdapter` because its table and document lookup are not Gestiona. The adapter returns every row, without topic or date filters, follows same-host next/page links when exposed, deduplicates by the source row identity, and marks pagination loops, caps, failed later pages, or failed attachment indexes as truncated. The board exposed one list page and no archive or pagination links on the capture date; common `page`, `pag`, `pagina`, `offset`, `start` and `p` query attempts did not expose a second page. The 20 rows displayed are therefore the complete currently exposed list, not a claim that the site offers an unlinked historical archive.

The public “Ver” action calls `obtener_docs.php` and returns document metadata. The capture records the file name, document date, document number, official document-index endpoint and official POST download endpoint. The portal does not put a reusable direct attachment URL in the notice HTML; the download requires the public document token from the live response. The run did not download attachment bodies.

Evidence from the live `municipio.anuncios_runner.update` run is in `evidence/`:

- `tablon-oficial.html`: fetched source page.
- `anuncios.jsonl` and `anuncios_state.json`: runner output using `manifest._output_dir = evidence/`.
- `attachment-index.json`: captured notice dates and associated public document-index metadata.

## Live result (2026-12-05)

- Board list pages visited: 1; additional pagination requests: 0; notices: 20. The mirror itself exposed one page, but the union is flagged `truncated: true` because the official municipal-domain board URL returned HTTP 202 with an empty body and could not be inspected. This preserves the mirror notices while recording the inaccessible-source gap.
- Published dates are explicit on all 20 notices. The date range is 2022-12-12 to 2026-10-30. Each of the 20 notices exposes one associated document index entry. Some files also provide a document timestamp and filename; no expediente, category, or procedure field is shown in the notice table.
- Source fields retained: title, publication date, processing unit, description, municipal board URL, source record identifier, associated document title, filename, document date/identifier, and official document endpoints. IDs are stable hashes of the board record and source document identifiers.
- Runner result: `status: ok`, 20 rows, 0 pagination clicks, partial snapshot (`complete: false`) due to the inaccessible municipal-domain board URL. Class counts were `otros: 17`, `subvencion: 1`, `hacienda_presupuesto: 1`, `organos_gobierno: 1`; classification does not filter captured notices.
- The inactive Gestiona endpoint and the inaccessible municipal website route are source limitations. The working Diputación-hosted electronic office is an official municipal alternative; no other accessible municipal mirror or archive was found. The exposed board capture is non-empty and parser tests pass.

## Planning and other datasets

No reliable, current municipal planning feed was verified from the accessible official material, so `proyectos.enabled` is false. This does not affect the all-category notice capture; notices about planning remain included with every other board notice. `licencias.enabled`, `schedule.enabled`, and `geocode.jitter_missing` remain false as requested.

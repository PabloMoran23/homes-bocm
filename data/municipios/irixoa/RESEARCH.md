# Irixoa source research

## Municipal notices

The official municipal notice board is the SXC board operated on the Diputación da Coruña platform:

- [Tablón de anuncios, Spanish](https://sede.irixoa.es/sxc/es/informacion/tablon/)
- [Taboleiro de anuncios, Galician](https://sede.irixoa.es/sxc/gl/informacion/tablon/)
- [Irixoa electronic office](https://sede.irixoa.es/sxc/es/)

The Spanish and Galician views are language copies of the same official municipal board, not separate general feeds. Both were queried with an empty text search. The source says its ordinary list displays only the 100 most recent notices and links ten pages. Its archive search accepts publication-date bounds; the adapter uses the broad interval `01/01/1900`–`31/12/2099` to expose the full archive without selecting notice subjects or categories. On the capture date the Spanish archive reported 137 results and the Galician archive 136. Their union contained 137 distinct document IDs; one Spanish notice (`noticia_2021_0012.html`) was absent from the Galician copy. The result counts matched parsed listings.

The adapter visits each archive result page and every distinct notice detail page. The live capture on 2026-12-06 fetched one archive results page per language and 137 detail pages. It produced 137 unique records and the shared runner wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` with `complete: true`. No page or detail fetch failed. The ordinary list's ten links correspond to `page=1` through `page=10`; a direct request for unlinked `page=11` returned HTTP 500, but this did not limit capture because both archive result counts were fully returned and reconciled.

All 137 captured records have an explicit publication date and source category. Documented publication dates range from `2013-04-17` through `2026-10-22`. The detail pages exposed an expediente for 92 records, body description text for 35, and one or more attachment links for 91. The SXC page does not expose a distinct procedure or end-date field; these are left empty. Source categories are preserved verbatim, including capitalization and long labels. Each notice URL and available expediente, description, and download URL are retained. The capture remains pending classification for the shared downstream pipeline.

The archive is the only dedicated municipal notice list discovered. The Galician copy is included in the union and deduplicated by SXC document ID. General provincial and national gazettes and the independent procurement service are not part of this municipal board capture. Useful related links include the [Irixoa transparency portal](https://sede.irixoa.es/sxc/es/portal_transparencia/) and its [Plans and Programmes section](https://sede.irixoa.es/sxc/es/portal_transparencia/Institucional_Organizativa/Planes_y_Programas/Planes_Programas.html); the latter had headings but no published plan records on inspection. The [Perfil del Contratante](https://contrataciondelestado.es/wps/poc?uri=deeplink%3AperfilContratante&ubicacionOrganica=%2BssIv9c0O8Q%3D) is a separate procurement service and is not included in the notice board capture.

## Planning, licences, and schedule

No reliable public feed of adopted or in-progress municipal planning records was found. The transparency portal's Plans and Programmes page contains category headings but no records, and the SXC urban-planning procedure entries are application procedures rather than a planning-project register. `proyectos.enabled` therefore remains false. Notice-board announcements mentioning planning remain included in the all-subject capture; they do not establish a separate, verified planning feed. No public register of granted licences or municipal event schedule was verified, so licences and schedule remain disabled. Missing geocodes are not jittered.

## Verification

Parser tests: `python -m unittest municipio.test_irixoa` (5 tests passed), using `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`.

Live capture: `municipio.anuncios_runner.update(manifest)` with `manifest._output_dir` set to the workspace `evidence/` directory; result was 137 rows, zero pagination clicks, and `truncated: false`.

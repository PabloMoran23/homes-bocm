# Cifuentes — INE 19086

## Notice sources reviewed

- [Official Gestiona notice board](https://cifuentes.sedelectronica.es/board/) — verified with an anonymous public read on 2026-12-06. The shared `municipio.gestiona_board.read_board` reader opened the initial listing and followed its two Wicket “Mostrar más” requests (3 listing pages total). It returned 21 notices. All 21 had a title, preview-document URL, publication date, expediente, procedure, original category (`Anuncios`) and description. Publication dates range from 2023-06-26 to 2026-12-02. No end dates were present.
- [Portal Local de Transparencia — Tablón de anuncios](https://portaldetransparenciacifuentes.wordpress.com/pagina-de-inicio/65-2/tablon-de-anuncios/) — municipal-branded legacy transparency mirror, read on 2026-12-06. The page contains 8 unique public document links (including two separate procurement documents for the POM work); repeated “Descarga” link was deduplicated. It has no exposed pagination. Five records have an explicit date in the displayed title; three do not. This is a fixed, selected legacy archive, not evidence of a complete historical register. The archive parser returns all its linked public documents, without subject or date filters.
- [Municipal website, Actualidad](https://www.cifuentes.es/actualidad-1) — inspected as a separate official page because it labels a “TABLÓN DE ANUNCIOS” section. The publicly rendered section contained only the heading and no notice items or linked documents, so it is not an extractable feed.
- The current municipal site’s [Sede Electrónica link](https://www.cifuentes.es/about-3) leads to the Gestiona portal. The board is therefore the active official publication list. The legacy transparency mirror is included as a dedicated municipal notice archive.

## Live capture and coverage

The live `municipio.anuncios_runner.update` run wrote to the supplied `evidence/` directory on 2026-12-06. It returned `status=ok`, 29 rows, 2 board-page clicks and `truncated=false` (`complete=true` in `anuncios_state.json`). The union comprises 21 live-board notices and 8 linked archive documents, with no duplicate document/title-date records found. The four fetched pages/requests were the board’s first listing, its two session-bound pagination responses, and the transparency archive page. The board records expose title, URL, publication date, expediente, procedure, category and description; the archive exposes title, document URL and, where printed in the title, publication date. There are 26 records with a documented publication date in the union, 21 with expediente/procedure/category/description, and no explicit end dates. Records are left `pendiente` for shared-pipeline classification.

The capture covers every item exposed by the active board and every linked document on the archive page as read. The static mirror does not claim to be a complete historical archive; no older pagination or additional archive index was exposed. The general [Boletín Oficial de la Provincia de Guadalajara](https://boletin.dguadalajara.es/boletin/) is a separate provincial gazette, not a dedicated Cifuentes board or issue archive, so it is outside this municipal capture. Independent procurement feeds are also outside scope. Neither omission makes the municipal board incomplete.

## Planning, licences and schedule

- Cifuentes has official planning documentation in the legacy transparency portal: [Planeamiento Urbanístico](https://portaldetransparenciacifuentes.wordpress.com/pagina-de-inicio/urbanismo/planeamiento-urbanistico/) and [Normas Urbanísticas](https://portaldetransparenciacifuentes.wordpress.com/pagina-de-inicio/urbanismo/normas-urbanisticas/). These are static documents, including a 2017 public-exposure notice and plan documents, rather than a reliable feed of current municipal development projects.
- The Junta de Comunidades provides [regional planning information](https://urbanismo.castillalamancha.es/planeamiento) and a [municipal planning section](https://urbanismo.castillalamancha.es/planeamiento/planeamiento-municipal), plus a regional viewer. This is useful reference material for adopted planning instruments, but it does not expose a dependable Cifuentes project feed in the reviewed pages. `proyectos.enabled` is therefore false; no project inventory is represented as current or complete.
- No reliable public register of granted licences was found (`licencias.enabled: false`). Scheduling remains disabled and `geocode.jitter_missing` is false.

## Validation and evidence

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cifuentes` — 3 tests passed. Tests cover a non-urbanism employment notice, shared-reader pagination, and union of board and archive records.
- Live evidence: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
- The adapter uses the shared Gestiona reader for the active board and unions the dedicated transparency archive. Archive fetch/parse failures, newly exposed pagination, response caps, and Gestiona reader truncation are surfaced as `truncated=true` while retaining successfully fetched board rows.

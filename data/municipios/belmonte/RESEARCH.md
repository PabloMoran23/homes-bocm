# Belmonte municipal adapter research

Capture reviewed on 2026-12-06 using public, read-only HTTP access.

## Notice sources and coverage

1. **Official Gestiona notice board:** [https://belmonte.sedelectronica.es/board/](https://belmonte.sedelectronica.es/board/)
   - Returned HTTP 200 and a valid `AdvertisementBoardListPanel` listing.
   - Read with the shared `municipio.gestiona_board.read_board` reader through the adapter's multi-source reader. The listing exposed four notices, no “Más publicaciones” control, and no archive or additional public list link. Result: 4 rows, 0 pagination clicks, `truncated=false`.
   - The municipal home page [https://belmonte.sedelectronica.es/info.0](https://belmonte.sedelectronica.es/info.0) exposes a board preview; it links to the same board, not a separate archive.
2. **Diputación-hosted dedicated municipal board:** [https://belmonte.dipucuenca.es/index.php/joomla/2014-01-17-01-10-07](https://belmonte.dipucuenca.es/index.php/joomla/2014-01-17-01-10-07)
   - The Belmonte municipal site labels this page “TABLÓN DE ANUNCIOS.” It returned HTTP 200, but contained no notices, document links, paging controls, or archive link on the review date. Its home page [https://belmonte.dipucuenca.es/](https://belmonte.dipucuenca.es/) links to this page and to the Gestiona sede. No additional municipal publication list was exposed.
   - This empty page is not treated as an access failure. The adapter checks this page on each capture and unions its deduplicated notices with the shared Gestiona reader; the live mirror check contributed zero rows.
3. **Municipal website:** [https://www.belmonte.es/](https://www.belmonte.es/) and the published ordinances page [https://www.belmonte.es/ordenanzas-reguladoras/](https://www.belmonte.es/ordenanzas-reguladoras/) returned HTTP 403 from this reader. The live municipal pages could not be inspected. Search indexing and older linked PDF files do not establish an exposed current notice board or a complete publication archive, so this is recorded as a site access limitation, not used as a substitute feed.

The general [Boletín Oficial de la Provincia de Cuenca](https://www.dipucuenca.es/bop) is a useful separate official reference, but it is a province-wide gazette, not a dedicated Belmonte board or municipal issue archive. It is outside this municipal capture. The independent [Perfil del Contratante](https://contrataciondelestado.es/wps/portal/plataforma) is likewise not included.

## Live capture

Executed `municipio.anuncios_runner.update` with the loaded Belmonte manifest and `manifest._output_dir` set to this workspace's `evidence/` directory. The adapter successfully read both public sources. Output: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

- Status `ok`; 4 notices; 0 pagination clicks; complete snapshot (`truncated=false`); all rows pending shared classification.
- Source fields available: title, official preview-document URL, publication date, expediente, original category, original procedure, and description. No end dates, file names, or attachment URLs were exposed in the board rows. The notices’ dates are explicitly shown in the source.
- Captured notices:
  - 2026-12-02 — “Anuncio del Resultado de Baremación EJERCICIO PRÁCTICO Peón Oficios Varios”; expediente 54/2026; Empleo Público; Selecciones de Personal y Provisiones de Puestos.
  - 2026-11-18 — “Anuncio del Resultado de Baremación Definitiva Primer Ejercicio y Convocatoria del Ejercicio Práctico”; expediente 54/2026; Empleo Público; Selecciones de Personal y Provisiones de Puestos.
  - 2026-11-11 — “bop icio aprobacion inicial”; expediente 356/2026; Anuncios; Disposiciones Normativas.
  - 2026-10-21 — “BANDO AVERÍA TUBERÍA MANCHEGA”; expediente 118/2023; Bandos; Campañas de Imagen y Promoción.

## Planning, projects, and licences

The Junta de Comunidades de Castilla-La Mancha offers [municipal planning information](https://urbanismo.castillalamancha.es/planeamiento/planeamiento-municipal/instrumento-planeamiento-municipal), [provincial supplementary rules](https://urbanismo.castillalamancha.es/sites/default/files/2022-09/nnsspp_cu_1995_0.pdf), and a [municipal planning viewer](https://castillalamancha.maps.arcgis.com/apps/webappviewer/index.html?id=e97e8c22f2044b1187051687f8f64d88). These are useful references, but the reviewed official pages did not provide a reliable, current Belmonte project or modification feed. The Ministry's [municipal planning database](https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/2024_06_27_Castilla-La-Mancha.pdf) lists Belmonte's general instrument as Normas Subsidiarias (1993); it is a dated inventory, not an update feed. A 2009 Junta commission act mentions Modificación Puntual No. 2 during review, but it is not evidence of a current approved project feed. Accordingly `proyectos.enabled=false`; no ordinary project records are being synthesized from the existing-plan inventory. `licencias.enabled=false` because no reliable public municipal licence register was verified.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_belmonte` passes two deterministic tests: a non-urbanism notice retains its source metadata, and the shared reader follows a second page and returns both pages without marking the completed read truncated.

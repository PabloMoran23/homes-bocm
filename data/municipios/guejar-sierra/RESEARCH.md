# Güéjar Sierra (Granada)

## Official announcement sources

- Municipal electronic notice board: <https://guejarsierra.sedelectronica.es/board/>. The official seat home page lists current notices from different areas and links to the board. The board is a Gestiona `*.sedelectronica.es` board, so `municipio.gestiona_board` is configured to read all pages, preserving source category, procedure, dates, expediente, document URL and other available cells. No subject, category or date filters are applied.
- Official seat home page: <https://guejarsierra.sedelectronica.es/info.0>.
- Municipal website notice entry points: <https://www.guejarsierra.es/el-ayuntamiento/normativa-municipal/>. These pages are useful references but do not expose a distinct, comprehensive notice archive in addition to the electronic seat board.
- Municipal Bando archive: <https://www.guejarsierra.es/el-ayuntamiento/normativa-municipal/bandos/>. This official list exposes a Bando document separately from the active seat board, so the adapter captures its file link and unions it with the shared Gestiona reader.
- Employment and subsidy information pages: <https://www.guejarsierra.es/el-ayuntamiento/oferta-publica/empleo-publico/> and <https://www.guejarsierra.es/el-ayuntamiento/oferta-publica/subvenciones/>. These are department information pages; notice postings are published on the seat board. Procurement is linked at <https://www.guejarsierra.es/proveedores/> but is a separate procurement service and outside this capture.
- BOP Granada: <https://bop.dipgra.es/publica/consulta-de-bops/buscador/>. This is the general provincial gazette, not a dedicated municipal board or municipal issue archive, so it is outside this capture. Likewise separate procurement systems are outside the municipal notice capture.

## Live capture

Live capture was run on `2026-12-06` through `municipio.anuncios_runner.update`, with `manifest._output_dir` set to this workspace's `evidence/` folder. The runner returned `status=ok`, `rows=9`, `clicks=0`, `truncated=false` (`complete=true` in `evidence/anuncios_state.json`). Two public pages were visited: the current seat board and the municipal Bando archive. The board contained eight rows and exposed no further-page control; the Bando archive exposed one additional file link. No separate archive link was exposed from the seat itself. The public Bando archive item is included in the union.

Eight seat-board notices explicitly provided publication dates, expediente, procedure, original category and description. Their publication dates range from `2026-05-04` through `2026-12-01`; no end dates were present. The captured categories include `Empleo Público`, `Anuncios` and `Ordenanzas y reglamentos`; procedures include personal selection, padrón, generic proceedings, subsidies and fiscal ordinances. These include non-urbanism notices. Each seat-board row has a stable Gestiona ID and an absolute public `preview-document` URL. The preview page exposes the electronic PDF and a “Descargar una copia” link; the shared Gestiona reader retains the preview URL as the document link. One additional Bando notice has no explicit date or procedure on the archive page; its original category and absolute PDF attachment link are preserved. No pages failed and no page cap or loop was reached.

## Planning and licence coverage

The municipal site publishes the historic Normas Subsidiarias/adaptation documents at <https://www.guejarsierra.es/el-ayuntamiento/areas-municipales/area-de-urbanismo/normas-subsidiarias/> and historic planning plans, but research did not verify a current, reliable feed of active planning cases with publication metadata. `proyectos.enabled` therefore remains false; this does not disable notices in the all-subject electronic board. `licencias.enabled` is false because no public reliable register of granted licences was found. Schedule capture is disabled and missing geocodes are not jittered.

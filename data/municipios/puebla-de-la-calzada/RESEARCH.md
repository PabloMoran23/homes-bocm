# Puebla de la Calzada: source research

## Municipal notice sources

- **Official electronic notice board:** [https://puebladelacalzada.sedelectronica.es/board/](https://puebladelacalzada.sedelectronica.es/board/). The Ayuntamiento's official [electronic-sede homepage](https://puebladelacalzada.sedelectronica.es/info.0) links this board. It lists notices across all original categories and procedures, including employment, procurement/patrimony, norms, subsidies, government and other announcements. The manifest enables the shared Gestiona reader and fixes this official URL.
- **Sede archive:** the homepage also links “Archivo”, but its link redirects to the sede's “Identificación electrónica” page and says that identification is required. The archive is therefore not publicly readable and was not captured. The public active board remained readable and returned notices. This is a historical-archive coverage gap; it does not mean the active notice board is incomplete.
- **Municipal website bandos page:** [https://puebladelacalzada.es/bandos-municipales/](https://puebladelacalzada.es/bandos-municipales/) is an official municipal page titled “Bandos Municipales”, but on the research date it contained only the page heading and no published bando entries or archive. It is not a second accessible notice feed. The municipal [employment page](https://puebladelacalzada.es/empleo/) directs users to the sede notice board and mentions a municipal notice board; no separate public digital list was linked there.
- **Useful official employment mirror:** [Diputación de Badajoz's employment board](https://www.dip-badajoz.es/templeo/ofertas/6147) has a Puebla de la Calzada employment listing. It is a Diputación employment service for individual offers, rather than a dedicated municipal board or gazette, and the municipal sede already publishes those notices. It is noted as a useful link but is not treated as an additional municipal-wide feed. The general [Boletín Oficial de la Provincia](https://www.dip-badajoz.es/bop/) and independent procurement services are outside this municipal capture.

## Planning and related feeds

The official [Urbanismo page](https://puebladelacalzada.es/urbanismo/) describes the planning remit and says technical plans and documentation are “disponibles próximamente para descarga”; it does not expose a live inventory or feed of planning cases. The official site links static planning material, including the [Plan General Municipal normativa PDF](https://puebladelacalzada.es/wp-content/uploads/2016/09/NORMATIVA-DE-ORDENACION.pdf), but this is not a reliable current feed of projects/notices. Accordingly `proyectos.enabled` is false. No licence register was verified (`licencias.enabled: false`).

## Live capture evidence

Capture executed with the requested local virtualenv using `municipio.anuncios_runner.update`; the loaded manifest's `_output_dir` pointed to `evidence/`.

- Board requested: [https://puebladelacalzada.sedelectronica.es/board/](https://puebladelacalzada.sedelectronica.es/board/)
- Result: `status=ok`, **60 rows**, **6** “Mostrar más” (Wicket AJAX) clicks, `truncated=false`, state `complete=true`.
- Pages visited: initial board plus six successive Wicket “Mostrar más” responses (seven listing responses total). The reader followed the session-bound AJAX links; `?page=N` is not used as a substitute.
- Dates: all **60/60** rows have source publication dates, from **2015-03-12** to **2026-12-04**. Dates are normalized to ISO `YYYY-MM-DD`; no date was inferred.
- Available source metadata: all rows have title, expediente, procedure, source category, description, official preview-document URL, and stable Gestiona document ID. Source categories: Órganos de gobierno (43), Anuncios (8), Empleo Público (6), Ordenanzas y reglamentos (2), Ayudas y Subvenciones (1). Original procedures are kept (24 “Procedimiento Genérico”, 13 “Convocatoria de Sesión del Pleno.”, 9 “Órganos Colegiados”, 3 personnel selection, and other source labels). The reader's document preview URL is retained; there are no separately exposed attachment links in the board rows.
- Partial coverage: the authenticated historical archive was inaccessible anonymously, as described above. The live public board itself was traversed to its end without a reader cap or failed page. Results are preserved in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The capture covers every notice the public active board exposed, without subject or date filters. Captured notices remain `clase: pendiente` for the shared later-classification pipeline.

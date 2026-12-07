# Beniarrés: research and capture coverage

## Official sources checked

- [Municipal electronic notice board](https://beniarres.sedelectronica.es/board/) — official dedicated Gestiona board; the municipal site's [Urbanismo page](https://www.beniarres.es/el-ayuntamiento/concejalias/urbanismo/) links to the same e-office under “Tablón de anuncios”. The public `/board/` route returned HTTP 200 without authentication.
- [Municipal website](https://www.beniarres.es/) — official municipal site. Its e-office home route (`https://beniarres.sedelectronica.es/` and `/info.0`) redirected repeatedly in the live check. The board route remained directly accessible.
- [Urbanismo page](https://www.beniarres.es/el-ayuntamiento/concejalias/urbanismo/) — has two old documents about a Programa de Actuación Integrada and links to urbanism news; it is not an inventory of current projects.
- [VAERSA municipal planning page](https://desarrollo.vaersa.org/Planificacion/DetallePlanesMunicipio/28) — official Generalitat/VAERSA sectoral page for Beniarrés (INE 03028); it lists forest-fire prevention plans and the LOTUP landscape instrument, not a municipal urban-development project feed.
- The general BOP and independent procurement service were not included in the capture; neither was found to be a dedicated municipal board or municipal issue archive. The municipal board itself contains a notice titled “Anuncio BOP publicado”; that notice is included.

## Announcement capture

Configured the shared Gestiona reader with `anuncios.enabled: true` and the official board URL. The local live capture through `municipio.anuncios_runner.update` returned **6 notices**, **1 source page**, **0 pagination requests**, and `truncated: false`. All six source rows had document IDs and direct public preview URLs, plus title, expediente, procedure, original category, description, and publication date. Publication dates ranged from **2026-10-13** to **2026-11-11**. The non-urbanism coverage includes an employment appointment and a pair of electoral-location notices; no topic filtering is applied.

The captured page exposed no archive control, “show more” control, pagination link, or archive text, so no additional page was advertised by this route. The e-office home/info route failed because of a redirect loop; whether the landing page offers an archive could not be verified. The published page is preserved at [the municipal board](https://beniarres.sedelectronica.es/board/); the retrieved HTML snapshot, result JSONL, and completeness state are written under `evidence/` by the local capture.

## Projects, licences, and schedule

`proyectos.enabled` is false because the checked municipal planning page is a small historic document/news page rather than a reliable, refreshable inventory of active planning matters. VAERSA is useful sectoral planning context but does not fill that role. The official municipal page's linked historic documents and the VAERSA page are useful links, but are not parsed as current projects. Licences and schedule are disabled; no public grant/licence register or municipal schedule source was verified. Missing geocodes are not jittered.

## Validation

The adapter delegates board reads to `municipio.gestiona_board.read_board`; its tests use deterministic fixture HTML to verify an employment notice and a second page through the Wicket “more” control. Run with:

```sh
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_beniarres
```

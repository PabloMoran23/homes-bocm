# La Albuera: municipal publications and planning coverage

## Capture status

The live capture produced 73 unique, dated notices from the municipal archives and passed the parser tests. The capture is **partial and blocked for acceptance** because the municipality's advertised Tablón Virtual on the official seat does not return its notice list: the public data endpoint responds `La sección seleccionada no existe` for the section named by the page. A request without that section returns data for a different section, `Perfil del contratante`, and cannot establish that the Tablón Virtual is empty. The runner state is therefore `complete: false` (`truncated: true`).

Public alternative sources were available and captured read-only. Their content is useful coverage, but it does not resolve the inaccessible Tablón Virtual. See the saved listing pages and endpoint response in `evidence/sources/` and the machine-readable capture summary in `evidence/capture_summary.json`.

## Official sources and traversal

1. **Tablón Virtual, Ayuntamiento de La Albuera, hosted by Diputación de Badajoz**: [https://accede.dip-badajoz.es/portal/noEstatica.do?ent_id=14&idioma=1&opc_id=268&pes_cod=2](https://accede.dip-badajoz.es/portal/noEstatica.do?ent_id=14&idioma=1&opc_id=268&pes_cod=2). The page is the municipal seat's official public tablón. Visited the landing page and made one public read-only request to [https://accede.dip-badajoz.es/sede/tablonElectronico.do?pes_cod=2&ent_id=14&idioma=1](https://accede.dip-badajoz.es/sede/tablonElectronico.do?pes_cod=2&ent_id=14&idioma=1). The page's JavaScript specifies `subseccion=TABLON VIRTUAL`; the endpoint returned an error saying the selected section does not exist. A blank-section request returns an empty list under `Perfil del contratante`, so it is not treated as an empty tablón. The linked municipal host `https://sede.laalbuera.es/` serves the same page and endpoint; its certificate did not validate in the capture environment, and testing with certificate verification disabled confirmed the same backend response. **Tablón records captured: 0; coverage unresolved.**

2. **Municipal transparency, Publicaciones archive**: [https://prodirectseguridad.com/transparencia_albuera/publicaciones.php](https://prodirectseguridad.com/transparencia_albuera/publicaciones.php). This dedicated La Albuera transparency archive is hosted by Prodirect Seguridad and is linked from the official municipal website's Transparencia menu. Visited its single exposed archive page: 63 rows and 63 direct attachments under `https://prodirectseguridad.com/transparencia_albuera/archivos/publicaciones/`. The page exposes title, an explicit publication date and document filename/link; it does not expose a source category or procedure field. No pagination control was present.

3. **Official municipal website, Anuncios category**: [https://laalbuera.com/category/anuncios/](https://laalbuera.com/category/anuncios/). Visited one listing page, found 10 posts, and visited all 10 linked detail pages. The category exposes original category `Anuncios`; the posts supply titles, visible dates and descriptions. Document attachments are retained where linked. No next-page link was present. The category's WordPress public API independently reports 10 posts. This category includes public notices outside employment and is not filtered by topic.

The two captured archives were combined and exact title/date duplicates were merged while preserving source URLs and attachment links. They yielded **73 unique notices** (63 from Publicaciones and 10 from Anuncios; no exact title/date duplicates), all with documented dates from **2022-07-22** through **2026-11-18**. No dates were inferred. Available fields are title, publication date, source/listing URL, direct document or article URL, filename and attachment links; the municipal Anuncios category is retained where published, while absent category/procedure values remain empty. All new notices are pending shared-pipeline classification.

The capture visited 12 source pages successfully (one Publicaciones page, one Anuncios list page and ten Anuncios detail pages), in addition to the Tablón Virtual landing page and its failed data request. The runner reported 73 rows, `truncated: true`, and `complete: false`.

## Scope decisions and gaps

- The general [Boletín Oficial de la Provincia de Badajoz](https://www.dip-badajoz.es/municipios/municipio_dinamico/inicio/index_inicio.php?codigo=74) is not ingested as a feed: it is a separate provincial gazette, not a dedicated municipal board or issue archive. Individual BOP documents linked from the municipal publications archive remain included.
- The [municipal Perfil del Contratante](https://laalbuera.com/perfil-del-contratante/) directs readers to the national public procurement platform. That separate procurement service is outside this municipal capture. No missing coverage is attributed to it.
- The municipal web news pages, general news, and Bando Móvil are not treated as additional notice boards; the dedicated `Anuncios` category and transparency `Publicaciones` archive are captured.
- The official Junta de Extremadura [SITEX planeamiento portal](https://sitex.juntaex.es/SITEX/planeamiento) and Diputación's [La Albuera municipal EIEL sheet](https://imot.dip-badajoz.es/storage/media/Municipios/la-albuera.pdf) expose planning consultation or dated inventory information, not a reliable current municipal feed of planning proceedings/publications. No separate project rows are generated from these static references; `proyectos.enabled` is false. Licences and schedule are disabled, and missing geocodes are not jittered.

## Verification

Run with the required environment:

```sh
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_albuera
```

Result: 3 tests passed. The cases include a non-employment municipal notice, multiple-page archive traversal, explicit date/document preservation and a fail-closed page-shape check.

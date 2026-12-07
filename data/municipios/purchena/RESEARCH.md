# Purchena — source research and capture

## Municipal notices

The official municipal portal points to the Diputación de Almería Red Provincial platform. Its Purchena board page is [Tablón de Anuncios](https://www.purchena.es/Servicios/cmsdipro/index.nsf/tablon_view_entidad_rol.xsp?p=Purchena). The platform's own [notice query guide](https://www.dipalme.org/Servicios/cmsdipro/index.nsf/informacion.xsp?documentId=5B4D5ACCE8847FA4C1256CEC002F04FB&p=dipalme) documents a dedicated entity view and a separate archived entity view. The municipal page is the board, not the separate contractor profile.

The working active list source is [Purchena in the Red Provincial notice view](https://www.dipalme.org/Servicios/Tablon/Tablon.nsf/VporEntidadCategoria?OpenView&Count=5000&ExpandView&RestrictToCategory=Ayuntamiento+de+Purchena). It is expanded across categories and its document links resolve to official notice detail pages. The adapter followed the view's next-page link and visited **2 active-list pages**, then fetched the one listed detail page. It uses each notice's official document UNID in its stable ID and unions/deduplicates rows from the active and archived views.

### Live capture on 2026-12-06

- `municipio.anuncios_runner.update` wrote to `evidence/` as requested.
- Captured **1 notice**; the state has `clicks: 1` and `complete: false` (`truncated: true`). One subsequent active-view page was visited and contained no additional row.
- Notice: “APROBACIÓN DEFINITIVA DE LA ORDENANZA REGULADORA DE LA TASA DEL SERVICIO DE ABASTECIMIENTO DE AGUA POTABLE A DOMICILIO, SANEAMIENTO Y DEPURACIÓN”. Official detail: [notice](https://www.dipalme.org/Servicios/Tablon/Tablon.nsf/91ce5e2bd0967392c1256a0e003d1007/32fcbeb2fc5f00b4c12586b10034e38d?OpenDocument).
- The source documents publication date **2021-08-04**, original category **Normas**, procedure hierarchy **Ordenanzas / Ordenanza Reguladora**, and a PDF attachment: [ordinance PDF](https://www.dipalme.org/Servicios/Tablon/anexos.nsf/AC56347D19CB1F98C12586B100355640/$file/Ordenanza%20reguladora%20tasa%20servicio%20agua%208-3-2021.pdf). It gives no expediente reference. Its rendered detail text is retained as `descripcion` in `evidence/anuncios.jsonl`.
- The listing and detail contain no publication date for other notices; no dates were inferred.

## Coverage gaps

Direct live requests to the official municipal board page above are rejected by the host's public web protection. The public search index for that official page currently shows two board entries (an employment notice and the ordinance), while the accessible legacy entity view returned only the ordinance. This is a material mismatch: the accessible list does not prove it contains every current municipal notice. The adapter therefore marks the live capture truncated and this adapter remains **blocked pending a public, complete listing response**.

The official public archived view is [Purchena's archived entity list](https://www.dipalme.org/Servicios/Tablon/tablonarchivado.nsf/VporEntidadCategoria/?OpenView&RestrictToCategory=Ayuntamiento+de+Purchena). A read-only live request was rejected by the host with “La URL solicitada fue rechazada”; it did not provide an empty archive result. Archived notices are therefore not captured. The Diputación's [public archived-board landing page](https://www.dipalme.org/Servicios/cmsdipro/index.nsf/tablonhp_view.xsp?p=dipalme) is a province-wide landing page, not a dedicated Purchena archive, so it was not treated as a complete substitute.

Useful but separate sources:

- Purchena's [Perfil del Contratante](https://www.purchena.es/Servicios/cmsdipro/index.nsf/tablon_view_perfil.xsp?p=Purchena) is contractor-interest information. It is not part of this general municipal notice board capture.
- The [Boletín Oficial de la Provincia de Almería](https://app.dipalme.org/pandora/?view=boletines) is a province-wide gazette, not a dedicated Purchena board or municipal issue archive. It is not included in this capture.

## Planning, licences and schedule

The official [Urbanismo information page](https://www.purchena.es/Servicios/cmsdipro/index.nsf/informacion.xsp?documentId=55897CB62D20D2F1C1257723003005B2&p=Purchena) lists Normas Subsidiarias, the PGOU, works licences and related services, but does not expose a current inventory or reliable planning feed. `proyectos.enabled` is therefore false. No public register of granted licences or municipal event schedule was verified; `licencias.enabled` and `schedule.enabled` are false. Missing coordinates remain missing (`geocode.jitter_missing: false`).

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_purchena` passes. Tests cover a non-urbanism employment notice and a multi-page view with preserved categories and details.

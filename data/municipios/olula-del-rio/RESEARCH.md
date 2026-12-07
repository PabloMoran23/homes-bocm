# Olula del Río: municipal notice and planning coverage

## Notice sources

- **Current official electronic board:** [https://oluladelrio.sedelectronica.es/board/](https://oluladelrio.sedelectronica.es/board/). The municipal sede identifies itself as Olula del Río's electronic office and links its notice board. It is a Gestiona board, so `OlulaDelRioAdapter` delegates parsing and pagination to the shared reader. Captures retain every exposed row, including its globally stable Gestiona document ID, preview-document URL, title, explicit publication date, expediente, procedure, category and description. No subject, category or date filters are applied.
- **Official Diputación-hosted municipal historical board:** [https://www.dipalme.org/Servicios/cmsdipro/index.nsf/tablon_view.xsp?p=OlulaR](https://www.dipalme.org/Servicios/cmsdipro/index.nsf/tablon_view.xsp?p=OlulaR). Its menu identifies the entity-specific Tablón and provides a **Histórico** view at [https://www.dipalme.org/Servicios/cmsdipro/index.nsf/tablonhp_view.xsp?OpenPage&p=OlulaR](https://www.dipalme.org/Servicios/cmsdipro/index.nsf/tablonhp_view.xsp?OpenPage&p=OlulaR). The historical index is publicly readable and exposes year groups 2021 through 2011, but the GET response contains no notice records; the groups are XPages controls that need interactive postbacks. This access route was checked, but individual historical entries could not be enumerated with the available read-only requests. The adapter therefore marks every current-board capture `truncated` so downstream sync will not treat the active list as the complete current-plus-archive union. Historical coverage remains incomplete.
- **Separate feeds:** the Diputación's general BOP and independent procurement services are not municipal-board mirrors and are excluded from capture. The municipal board links the Diputación BOP subscription separately; that is useful for follow-up, not part of this feed.

## Live capture

Ran `municipio.anuncios_runner.update` with `manifest._output_dir` set to the supplied `evidence/` folder. The official current board returned **12 notices from one page**, with no Gestiona “Mostrar más” clicks. The reader preserved all rows without filtering and wrote them as pending classification. The source dates were 2026-08-05 (3), 2026-10-05 (1), 2026-10-13 (1), 2026-11-16 (1), 2026-11-25 (2), 2026-11-27 (1), 2026-11-30 (1), 2026-12-02 (1), and 2026-12-03 (1). Categories were Empleo Público (7), Anuncios (3), and Ayudas y Subvenciones (2). The page supplied title, source URL, expediente, procedure, category, description, document ID, and publication date; it did not supply an end date. No dates were inferred. The capture state reports `complete: false` because the official archive index remains unread.

## Planning and other outputs

No reliable municipal planning feed was verified, so `proyectos.enabled` is false and no planning records are emitted. Licences and schedule are disabled. `geocode.jitter_missing` is false. No coordinates are inferred.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_olula_del_rio` passes. Tests cover a non-urbanism employment notice with original category/date metadata, reading across multiple Gestiona pages, and the partial state for the exposed but unreadable historical archive.

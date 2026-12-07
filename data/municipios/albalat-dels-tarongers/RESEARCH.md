# Albalat dels Tarongers: source research

## Notice capture

The official electronic seat identifies its notice board as **Tauler d'anuncis** and links it to the Gestiona board at [https://albalatdelstarongers.sedelectronica.es/board/](https://albalatdelstarongers.sedelectronica.es/board/). The municipality's [home page in the seat](https://albalatdelstarongers.sedelectronica.es/info.0) repeats the current board notice and its “Més publicacions” link opens `/board/`; the homepage check did not expose a distinct additional archive.

The board read used the shared Gestiona reader. The live read visited the board's first page, found one row and no “Mostrar más”/pagination control, made 0 AJAX pagination requests, and returned `truncated: false`. The row is `EXPOSICION PUBLICA PADRON FISCAL VADOS Y CASILLEROS 2026` (expediente `1309/2026`), with publication date `2026-11-11`, original category `Edictes`, procedure `Acceso a la Información Pública`, description “ABIERTO EL PLAZO DE PAGO DE LOS RECIBOS DE VADOS Y CASILLEROS, EJERCICIO 2026”, and official document URL [https://albalatdelstarongers.sedelectronica.es/preview-document/8d5bac7e-82f6-4769-b013-827bd0c7412a](https://albalatdelstarongers.sedelectronica.es/preview-document/8d5bac7e-82f6-4769-b013-827bd0c7412a). No end date is shown.

The official municipal site's distinct [Exposición Pública](https://www.albalatdelstarongers.es/es/exposicion-publica/) page is a public archive of exposure notices and documents. It is included in the union, with its linked documents and text descriptions. The page has no page-navigation control. It contributed 18 unique entries; its notice blocks show no publication-date, category, procedure, or expediente fields, so these remain unset. Items include a non-urbanism employment notice (the seasonal pool attendants), public fiscal notices, an administrative collaboration agreement, and other exposed municipal or agency notices. The reader does not filter by subject or category. The live union capture produced 19 unique records total (1 seat board + 18 archive), all marked `pendiente`; state is `complete: true`.

The municipal homepage archive and the electronic-seat homepage were checked as well. The electronic-seat homepage repeated the single board row and linked to the board. No additional municipal notice archive or municipal gazette was identified. The municipal archive includes copies of notices that also appear in official provincial publications; the general [Boletín Oficial de la Provincia de València](https://bop.dival.es/bop/xhtml/anuncio.xhtml) is not ingested as an independent feed. The municipality's [Perfil del Contractant](https://contrataciondelestado.es/wps/portal/!ut/p/b1/jY7LCsIwEEW_xQ8oM2naFJdR-4iI1qrRzEYCVgmYdiMifr21-1Znd-GcewcIDEs4Z4JhCCegxj7dzT5c29g7GCBKzlKnW6mmHPOqTDGcVYmIsk0XEbS3L-fdu77AHkz5LSAxKPQLpgNw4CT-58d8HumlLsVO5YiqyBarA4sxD8Uv_wjUI2MNPTD24vgIwrpofQ2eXEDVda) is a separate procurement service and is outside this municipal-board capture.

## Planning output

The official [Urbanismo page](https://www.albalatdelstarongers.es/es/urbanismo/) publishes a stable named document list. The adapter returns its six planning/management documents as the normal project output: the forest-fire prevention plan, Modification No. 3 of the subsidiary rules, rural paths inventory, UE-2 internal reform plan, subsidiary rules, and urban planning rules. The live capture found 6 rows. No publication dates or project coordinates are stated in the listing, so none are inferred; the rows are not marked publication-ready because this page does not provide project geometry. This is a document inventory, not a complete geospatial project register.

No reliable public licence register or execution schedule was found. Licences and schedule are disabled; missing-coordinate jitter is disabled.

## Capture evidence and validation

The local capture was written to `evidence/`: `anuncios.jsonl`, `anuncios_state.json`, `proyectos.jsonl`, and HTML snapshots of the seat board, seat homepage, municipal exposure archive, and Urbanismo page. The three capture feeds/pages were read live (Gestiona board, Exposición Pública archive, and Urbanismo planning inventory); the seat homepage was separately checked for an additional listing. The shared reader visited one board page with no pagination requests. The archive and planning source each used one page. No page failures or caps occurred.

`python -m unittest municipio.test_albalat_dels_tarongers` passes all 3 deterministic tests, including non-urbanism coverage and multiple-page Gestiona parsing.

# Bóveda (27008), Lugo — research and capture coverage

## Municipal notices

Primary source: [official Bóveda electronic notice board](https://concellodeboveda.sedelectronica.es/board/), linked from the official [sede home](https://concellodeboveda.sedelectronica.es/info.0). It is an esPublico Gestiona `*.sedelectronica.es` board, so `anuncios.enabled: true` and the shared `municipio.gestiona_board` reader are configured in the manifest.

The live board's `Todos` view had five records on 2026-12-06. It contained notices from multiple subjects, including employment and budget/fiscal publications. The page has a title/description search form and a type selector, but this capture reads the unfiltered `Todos` list; it does not apply either filter. The returned page contained no `Mostrar más` pagination control and no link or selector for an archive. The shared reader visited the initial page only (`clicks=0`); the board result was complete according to the exposed interface. No separate official municipal notice-board mirror or public archive was found. The Ayuntamiento web address listed in FEGAMP, `http://www.boveda.gob.es/`, did not resolve during research. The Xunta planning register is an additional specialist planning source, not a notice-board mirror.

The live capture wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` using `municipio.anuncios_runner.update` with the manifest output directory redirected to `evidence/`. It yielded five notices, all with official preview-document URLs, source titles, expediente, procedure, original category, description, and publication date. Publication dates ranged from 2026-03-12 through 2026-12-02. No end dates were shown by the board. The notices remain pending classification. The dated live records include a non-urbanism employment-pool update (`Emprego Público`), confirming that the capture is not limited to planning topics.

The general [Boletín Oficial da Provincia de Lugo](https://deputacionlugo.gal/servizos/bop) and independent procurement feeds are not included: they are separate provincial/procurement services, and the municipal board is not incomplete for omitting them. The sede links to a Perfil de contratante, which may be useful for procurement, but this is outside the configured municipal-board capture.

## Planning feed

The official Xunta [Plans en tramitación](https://medioambiente.xunta.gal/en-curso) inventory exposes Bóveda entry `0490/2008`, “Plan xeral de ordenación muncipal do Concello de Bóveda”, with a dedicated [project detail](https://medioambiente.xunta.gal/en-curso?p_p_id=aaeRunning_WAR_aae&p_p_lifecycle=0&p_p_state=normal&p_p_mode=view&p_p_col_id=column-2&p_p_col_count=1&_aaeRunning_WAR_aae__spage=%2Fportlet_action%2Faae%2FdetalleProxecto%3Fid%3D490&_aaeRunning_WAR_aae_id=490). The source lists expediente `2010AAE0149`, promoter Concello de Bóveda, status “En curso”, consultation dates 2010-07-27 to 2010-08-26, and three linked procedure documents: Documento de inicio (2008-02-21), Addenda ó documento de inicio (2010-07-21), and Documento de referencia (2010-09-10). This is sufficient for the normal project output; the adapter preserves the Xunta page and document links and does not infer a publication or approval date or coordinates.

`licencias.enabled`, `schedule.enabled`, and `geocode.jitter_missing` are false. No public municipal licence register or execution schedule was verified.

## Validation record

- Official board URL fetched on 2026-12-06: HTTP 200; 5 parsed notices; `clicks=0`; `truncated=false`.
- Pages visited in notice capture: `https://concellodeboveda.sedelectronica.es/board/`.
- Planning pages inspected: inventory and Bóveda detail on `medioambiente.xunta.gal`; detail listed 3 dated documents.
- Test command: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_boveda`.
